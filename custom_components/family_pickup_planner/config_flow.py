"""Initial setup and editable settings via Home Assistant forms."""
from datetime import date

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector, config_validation as cv
from homeassistant.components.calendar import CalendarEntityFeature
from homeassistant.util import dt as dt_util
import logging

_LOGGER = logging.getLogger(__name__)

from .const import DOMAIN
from .models import DAYS, ValidationError, defaults, new_id, profile, validate, color_hex, color_rgb


def entity_selector(domain):
    return selector.EntitySelector(selector.EntitySelectorConfig(domain=domain))


def number():
    return selector.NumberSelector(selector.NumberSelectorConfig(min=0, max=1440, step=1, mode=selector.NumberSelectorMode.BOX))


class PlannerForms:
    """Shared wizard for config and options flows."""

    def _form(self, step, schema, suggested=None, error=None):
        return self.async_show_form(
            step_id=step,
            data_schema=self.add_suggested_values_to_schema(vol.Schema(schema), suggested or {}),
            errors={"base": error} if error else {},
        )

    async def async_step_general(self, user_input=None):
        if user_input is not None:
            self.draft.update(home_location=user_input["home_location"], home_minutes=user_input["home_minutes"],
                              holiday_calendar=user_input.get("holiday_calendar"))
            return await self.async_step_menu()
        return self._form("general", {
            vol.Required("home_location"): str, vol.Required("home_minutes"): number(),
            vol.Optional("holiday_calendar"): entity_selector("calendar"),
        }, {k: v for k, v in self.draft.items() if k in ("home_location", "home_minutes", "holiday_calendar") and v is not None})

    async def async_step_menu(self, user_input=None):
        return self.async_show_menu(step_id="menu", menu_options=["general", "child", "caregiver", "route", "profile", "remove", "finish"])

    def _choice(self, items, allow_new=True, group=None):
        options = [selector.SelectOptionDict(value=x["id"], label=x["name"]) for x in items]
        if allow_new:
            lang = getattr(self.hass.config, "language", "en")
            labels = {"children": ("Neues Kind hinzufügen", "Add new child"),
                      "caregivers": ("Neue Abholperson hinzufügen", "Add new caregiver"),
                      "routes": ("Neuen Arbeitsort hinzufügen", "Add new workplace")}
            label = labels.get(group, ("Neuen Eintrag hinzufügen", "Add new item"))[0 if lang.startswith("de") else 1]
            options.insert(0, selector.SelectOptionDict(value="new", label=label))
        return selector.SelectSelector(selector.SelectSelectorConfig(options=options, mode=selector.SelectSelectorMode.DROPDOWN))

    async def _select_item(self, group, step, user_input):
        if user_input is not None:
            self.selected = user_input["item"]
            self.group = group
            return await getattr(self, "async_step_" + step + "_details")()
        return self._form(step, {vol.Required("item", default="new"): self._choice(self.draft[group], group=group)})

    async def async_step_child(self, user_input=None):
        return await self._select_item("children", "child", user_input)

    async def async_step_caregiver(self, user_input=None):
        return await self._select_item("caregivers", "caregiver", user_input)

    async def async_step_route(self, user_input=None):
        return await self._select_item("routes", "route", user_input)

    def _old(self):
        return next((x for x in self.draft[self.group] if x["id"] == self.selected), {})

    def _put(self, item):
        items = self.draft[self.group]
        if self.selected == "new":
            items.append({"id": new_id(), **item})
        else:
            items[:] = [({**x, **item} if x["id"] == self.selected else x) for x in items]

    async def async_step_child_details(self, user_input=None):
        old = self._old()
        if user_input is not None:
            self._put({**user_input, "color": color_hex(user_input.get("color")), "person_entity": user_input.get("person_entity"), "profiles": old.get("profiles", [])})
            return await self.async_step_menu()
        return self._form("child_details", {vol.Required("name"): str, vol.Required("calendar"): entity_selector("calendar"), vol.Optional("color"): selector.ColorRGBSelector(), vol.Optional("person_entity"): entity_selector("person")}, {k:color_rgb(v) if k == "color" else v for k,v in old.items() if k in ("name","calendar","color","person_entity") and v is not None})

    async def async_step_caregiver_details(self, user_input=None):
        old = self._old()
        if user_input is not None:
            aliases = list(old.get("aliases", []))
            if old.get("name") and old["name"] != user_input["name"].strip():
                aliases.append(old["name"])
            self._put({"name": user_input["name"], "aliases": aliases, "calendar": user_input.get("calendar"), "color": color_hex(user_input.get("color")), "person_entity": user_input.get("person_entity")})
            return await self.async_step_menu()
        return self._form("caregiver_details", {vol.Required("name"): str, vol.Optional("calendar"): entity_selector("calendar"), vol.Optional("color"): selector.ColorRGBSelector(), vol.Optional("person_entity"): entity_selector("person")}, {k:color_rgb(v) if k == "color" else v for k,v in old.items() if k in ("name","calendar","color","person_entity") and v is not None})

    async def async_step_route_details(self, user_input=None):
        old = self._old()
        if user_input is not None:
            self._put(user_input)
            return await self.async_step_menu()
        return self._form("route_details", {vol.Required("name"): str, vol.Required("sensor"): entity_selector("sensor"), vol.Required("offset", default=5): number()}, {k:v for k,v in old.items() if k in ("name","sensor","offset")})

    async def async_step_profile(self, user_input=None):
        if not self.draft["children"]:
            return await self.async_step_child()
        if user_input is not None:
            self.profile_child = user_input["item"]
            return await self.async_step_profile_select()
        return self._form("profile", {vol.Required("item"): self._choice(self.draft["children"], False)})

    async def async_step_profile_select(self, user_input=None):
        child = next(x for x in self.draft["children"] if x["id"] == self.profile_child)
        german = self.hass.config.language.startswith("de")
        items = [{"id": "new", "name": "Neues Profil" if german else "New profile"}]
        items += [{"id": p["from"], "name": p["from"] + " · " +
                   " / ".join(p["times"][day] or "–" for day in DAYS)} for p in child["profiles"]]
        if user_input is not None:
            self.profile_date = user_input["item"]
            if self.profile_date not in {x["id"] for x in items}:
                return self._form("profile_select", {vol.Required("item"): self._choice(items, False)}, error="invalid_profile")
            return await self.async_step_profile_details()
        return self._form("profile_select", {vol.Required("item", default="new"): self._choice(items, False)})

    async def async_step_profile_details(self, user_input=None):
        child = next(x for x in self.draft["children"] if x["id"] == self.profile_child)
        schema = {vol.Required("from", default=dt_util.now().date().isoformat()): selector.DateSelector(),
                  vol.Optional("copy_monday", default=False): selector.BooleanSelector(),
                  **{vol.Optional(day): selector.TimeSelector() for day in DAYS}}
        selected = next((p for p in child["profiles"] if p["from"] == self.profile_date), None)
        suggested = {}
        if selected:
            suggested = {"from": selected["from"], **{k:v + ":00" for k,v in selected["times"].items() if v is not None}}
            schema[vol.Optional("delete_profile", default=False)] = selector.BooleanSelector()
        elif child["profiles"]:
            suggested = {k:v + ":00" for k,v in max(child["profiles"], key=lambda p:p["from"])["times"].items() if v is not None}
        if user_input is not None:
            if selected and user_input.get("delete_profile"):
                child["profiles"] = [p for p in child["profiles"] if p["from"] != selected["from"]]
                return await self.async_step_menu()
            try:
                try:
                    effective = cv.date(user_input["from"]).isoformat()
                except (vol.Invalid, TypeError, ValueError):
                    return self._form("profile_details", schema, user_input, "invalid_profile_date")
                if user_input.get("copy_monday"):
                    try:
                        monday = cv.time(user_input.get("monday"))
                        if monday.second or monday.microsecond or monday.tzinfo is not None:
                            raise ValueError("minute precision required")
                    except (vol.Invalid, TypeError, ValueError):
                        return self._form("profile_details", schema, user_input, "invalid_profile_monday")
                    suggested = {"from": effective, "copy_monday": False,
                                 **{day: monday.strftime("%H:%M:00") for day in DAYS}}
                    return self._form("profile_details", schema, suggested)
                times = {}
                for day in DAYS:
                    raw = user_input.get(day)
                    if raw is None or raw == "":
                        times[day] = None
                        continue
                    try:
                        parsed = cv.time(raw)
                        if parsed.second or parsed.microsecond or parsed.tzinfo is not None:
                            raise ValueError("minute precision required")
                        times[day] = parsed.strftime("%H:%M")
                    except (vol.Invalid, TypeError, ValueError):
                        _LOGGER.debug("Invalid pickup time for %s (type %s)", day, type(raw).__name__)
                        return self._form("profile_details", schema, user_input, "invalid_profile_" + day)
                p = profile(effective, times)
                child["profiles"] = sorted([x for x in child["profiles"] if x["from"] != p["from"]] + [p], key=lambda x:x["from"])
                return await self.async_step_menu()
            except ValidationError as err:
                return self._form("profile_details", schema, user_input, str(err))
        return self._form("profile_details", schema, suggested)

    async def async_step_remove(self, user_input=None):
        german = getattr(self.hass.config, "language", "en").startswith("de")
        labels = {"children": "Kind" if german else "Child",
                  "caregivers": "Abholperson" if german else "Caregiver",
                  "routes": "Arbeitsort" if german else "Workplace"}
        items = [dict(id=group + ":" + x["id"], name=x["name"] + " (" + labels[group] + ")")
                 for group in labels for x in self.draft[group]]
        if not items:
            return await self.async_step_menu()
        schema = {vol.Required("item"): self._choice(items, False),
                  vol.Required("confirm", default=False): selector.BooleanSelector()}
        if user_input is not None:
            if user_input.get("confirm") is not True:
                return self._form("remove", schema, user_input, "removal_not_confirmed")
            if user_input.get("item") not in {x["id"] for x in items}:
                return self._form("remove", schema, error="invalid_remove_item")
            group, item = user_input["item"].split(":", 1)
            self.draft[group] = [x for x in self.draft[group] if x["id"] != item]
            return await self.async_step_menu()
        return self._form("remove", schema)

    async def async_step_invalid(self, user_input=None):
        return await self.async_step_menu()

    async def async_step_finish(self, user_input=None):
        try:
            data = validate(self.draft)
        except ValidationError as err:
            return self.async_show_form(step_id="invalid", data_schema=vol.Schema({}), errors={"base": str(err)})
        # Inspect advertised features only; do not perform destructive test writes.
        problems = []
        required = int(CalendarEntityFeature.CREATE_EVENT | CalendarEntityFeature.UPDATE_EVENT | CalendarEntityFeature.DELETE_EVENT)
        for child in data["children"]:
            state = self.hass.states.get(child["calendar"])
            if state is None or state.state in ("unknown", "unavailable"):
                problems.append(child["calendar"] + ": unavailable")
            elif int(state.attributes.get("supported_features", 0)) & required != required:
                problems.append(child["calendar"] + ": create/update/delete required")
        for route in data["routes"]:
            state = self.hass.states.get(route["sensor"])
            if state is None or state.state in ("unknown", "unavailable") or state.attributes.get("unit_of_measurement") not in ("min", "minutes"):
                problems.append(route["sensor"] + ": unavailable or invalid unit")
            else:
                try:
                    from .models import minutes
                    minutes(float(state.state))
                except (ValueError, TypeError):
                    problems.append(route["sensor"] + ": invalid value")
        if user_input is not None and problems and not user_input.get("accept_warnings"):
            user_input = None
        if user_input is None:
            return self.async_show_form(
                step_id="finish", data_schema=vol.Schema({vol.Required("accept_warnings", default=False): selector.BooleanSelector()} if problems else {}),
                description_placeholders={
                    "warnings": "\n".join(problems) if problems else "–",
                    "children": str(len(data["children"])),
                    "caregivers": str(len(data["caregivers"])),
                    "routes": str(len(data["routes"])),
                    "profiles": str(sum(bool(child["profiles"]) for child in data["children"])),
                },
            )
        return await self._persist(data)


class FamilyPickupPlannerConfigFlow(PlannerForms, config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        self.draft = defaults()
        return await self.async_step_general(user_input)

    async def _persist(self, data):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        return self.async_create_entry(title="Family Pickup Planner", data={"settings": data})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return PlannerOptionsFlow()


class PlannerOptionsFlow(PlannerForms, config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        self.repository = self.config_entry.runtime_data
        self.revision, self.draft = self.repository.snapshot()
        return await self.async_step_menu()

    async def _persist(self, data):
        try:
            await self.repository.save(data, self.revision)
        except ValueError:
            return self.async_abort(reason="stale_settings")
        except OSError:
            return self.async_show_form(
                step_id="finish", data_schema=vol.Schema({}),
                errors={"base": "storage_failed"},
                description_placeholders={
                    "warnings": "–",
                    "children": str(len(data["children"])),
                    "caregivers": str(len(data["caregivers"])),
                    "routes": str(len(data["routes"])),
                    "profiles": str(sum(bool(child["profiles"]) for child in data["children"])),
                },
            )
        return self.async_create_entry(data={})
