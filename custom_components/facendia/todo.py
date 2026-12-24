"""Je Facendia-Einkaufsliste eine To-do-Entität, dazu eine für die Aufgaben."""

from __future__ import annotations

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .api import FacendiaError, FacendiaNotFoundError
from .const import DOMAIN, LIST_NAME
from .coordinator import FacendiaCoordinator
from .helpers import follow_up, item_to_todo, task_to_todo, todo_to_fields, todo_to_task


# Kennung der Aufgaben-Entität hinter der Kennung des Eintrags (Listen haben dort ihre Listen-ID).
TASKS_KEY = "aufgaben"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    """Legt Entitäten an und hält sie mit den Listen des Dienstes im Gleichschritt."""
    coordinator: FacendiaCoordinator = entry.runtime_data.coordinator
    known: set[str] = set()

    @callback
    def _sync_entities() -> None:
        if not coordinator.last_update_success or coordinator.data is None:
            return
        current = set(coordinator.data)
        new = current - known
        if new:
            known.update(new)
            async_add_entities(
                FacendiaTodoList(coordinator, entry, list_id) for list_id in sorted(new)
            )
        # Entitäten gelöschter Listen entfernen (auch solche aus früheren Läufen).
        registry = er.async_get(hass)
        for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
            list_id = reg_entry.unique_id.removeprefix(f"{entry.entry_id}_")
            if reg_entry.domain == "todo" and list_id != TASKS_KEY and list_id not in current:
                known.discard(list_id)
                registry.async_remove(reg_entry.entity_id)

    async_add_entities([FacendiaTasks(coordinator, entry)])
    _sync_entities()
    entry.async_on_unload(coordinator.async_add_listener(_sync_entities))


class FacendiaTodoList(CoordinatorEntity[FacendiaCoordinator], TodoListEntity):
    """Eine Facendia-Einkaufsliste als To-do-Liste."""

    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(
        self, coordinator: FacendiaCoordinator, entry: ConfigEntry, list_id: str
    ) -> None:
        super().__init__(coordinator)
        self._list_id = list_id
        self._attr_unique_id = f"{entry.entry_id}_{list_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Facendia",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def available(self) -> bool:
        return super().available and self._list_id in (self.coordinator.data or {})

    @property
    def name(self) -> str | None:
        """Name der Liste, damit Sprachbefehle die Liste beim Namen nennen können."""
        data = (self.coordinator.data or {}).get(self._list_id)
        return str(data.info.get(LIST_NAME) or "Facendia") if data else None

    @property
    def todo_items(self) -> list[TodoItem] | None:
        data = (self.coordinator.data or {}).get(self._list_id)
        if data is None:
            return None
        result: list[TodoItem] = []
        for item in data.items:
            fields = item_to_todo(item)
            result.append(
                TodoItem(
                    uid=fields["uid"],
                    summary=fields["summary"],
                    status=(
                        TodoItemStatus.COMPLETED
                        if fields["completed"]
                        else TodoItemStatus.NEEDS_ACTION
                    ),
                    description=fields["description"],
                )
            )
        return result

    @staticmethod
    def _completed(item: TodoItem) -> bool | None:
        return None if item.status is None else item.status == TodoItemStatus.COMPLETED

    async def async_create_todo_item(self, item: TodoItem) -> None:
        fields = todo_to_fields(
            item.summary, self._completed(item), item.description, full=False
        )
        try:
            await self.coordinator.client.add_item(self._list_id, fields)
        except FacendiaError as err:
            raise HomeAssistantError(f"Eintrag konnte nicht angelegt werden: {err}") from err
        await self.coordinator.async_refresh()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        if item.uid is None:
            raise HomeAssistantError("Eintrag ohne Kennung")
        fields = todo_to_fields(
            item.summary, self._completed(item), item.description, full=True
        )
        try:
            await self.coordinator.client.update_item(item.uid, fields)
        except FacendiaError as err:
            raise HomeAssistantError(f"Eintrag konnte nicht geändert werden: {err}") from err
        await self.coordinator.async_refresh()

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        try:
            for uid in uids:
                try:
                    await self.coordinator.client.delete_item(uid)
                except FacendiaNotFoundError:
                    continue  # schon gelöscht, z. B. in der App
        except FacendiaError as err:
            raise HomeAssistantError(f"Eintrag konnte nicht gelöscht werden: {err}") from err
        await self.coordinator.async_refresh()


class FacendiaTasks(CoordinatorEntity[FacendiaCoordinator], TodoListEntity):
    """Die Facendia-Aufgaben. Abhaken einer wiederkehrenden Aufgabe legt wie in der App die nächste an."""

    _attr_name = "Facendia Aufgaben"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
        | TodoListEntityFeature.SET_DUE_DATE_ON_ITEM
    )

    def __init__(self, coordinator: FacendiaCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{TASKS_KEY}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Facendia", entry_type=DeviceEntryType.SERVICE
        )

    @property
    def todo_items(self) -> list[TodoItem]:
        zone = dt_util.get_default_time_zone()
        result: list[TodoItem] = []
        for task in self.coordinator.todos:
            fields = task_to_todo(task, zone)
            result.append(
                TodoItem(
                    uid=fields["uid"],
                    summary=fields["summary"],
                    status=TodoItemStatus.COMPLETED if fields["completed"] else TodoItemStatus.NEEDS_ACTION,
                    description=fields["description"],
                    due=fields["due"],
                )
            )
        return result

    def _fields(self, item: TodoItem, current: dict | None) -> dict:
        completed = None if item.status is None else item.status == TodoItemStatus.COMPLETED
        return todo_to_task(item.summary, completed, item.description, item.due, current, dt_util.get_default_time_zone())

    async def async_create_todo_item(self, item: TodoItem) -> None:
        try:
            await self.coordinator.client.add_todo(self._fields(item, None))
        except FacendiaError as err:
            raise HomeAssistantError(f"Aufgabe konnte nicht angelegt werden: {err}") from err
        await self.coordinator.async_refresh()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        current = next((t for t in self.coordinator.todos if str(t["id"]) == item.uid), None)
        if current is None:
            raise HomeAssistantError("Diese Aufgabe gibt es nicht mehr")
        fields = self._fields(item, current)
        client = self.coordinator.client
        try:
            updated = await client.update_todo(item.uid, fields)
            if fields.get("done") and not current.get("done"):
                following = follow_up(updated, dt_util.now(), dt_util.get_default_time_zone())
                if following is not None:
                    await client.add_todo(following)
        except FacendiaError as err:
            raise HomeAssistantError(f"Aufgabe konnte nicht geändert werden: {err}") from err
        await self.coordinator.async_refresh()

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        try:
            for uid in uids:
                try:
                    await self.coordinator.client.delete_todo(uid)
                except FacendiaNotFoundError:
                    continue  # schon gelöscht, z. B. in der App
        except FacendiaError as err:
            raise HomeAssistantError(f"Aufgabe konnte nicht gelöscht werden: {err}") from err
        await self.coordinator.async_refresh()
