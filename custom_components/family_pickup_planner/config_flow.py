"""Initial setup and editable settings via Home Assistant forms."""
from datetime import date

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import section
from homeassistant.core import callback
from homeassistant.helpers import selector, config_validation as cv
from homeassistant.util import dt as dt_util
import logging

_LOGGER = logging.getLogger(__name__)

from .const import DOMAIN
from .models import DAYS, ValidationError, defaults, new_id, profile, validate, color_hex, color_rgb, notification_service, notification_time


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
                              holiday_calendar=user_input.get("holiday_calendar"), travel_offset=user_input.get("travel_offset", 5), waze_region=user_input.get("waze_region", "eu"))
            return await self.async_step_menu()
        return self._form("general", {
            vol.Required("home_location"): str, vol.Required("home_minutes"): number(),
            vol.Optional("holiday_calendar"): entity_selector("calendar"),
            vol.Required("travel_offset", default=5): number(),
            vol.Required("waze_region", default="eu"): selector.SelectSelector(selector.SelectSelectorConfig(options=["eu","us","na","il","au"], mode=selector.SelectSelectorMode.DROPDOWN)),
        }, {k: v for k, v in self.draft.items() if k in ("home_location", "home_minutes", "holiday_calendar", "waze_region", "travel_offset") and v is not None})

    async def async_step_menu(self, user_input=None):
        return self.async_show_menu(step_id="menu", menu_options=["general", "child", "caregiver", "route", "profile", "notifications", "remove", "finish"])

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
            self._put({**user_input, "color": color_hex(user_input.get("color")), "person_entity": user_input.get("person_entity"), "pickup_zone": user_input.get("pickup_zone"), "profiles": old.get("profiles", [])})
            return await self.async_step_menu()
        return self._form("child_details", {vol.Required("name"): str, vol.Optional("color"): selector.ColorRGBSelector(), vol.Optional("person_entity"): entity_selector("person"), vol.Optional("pickup_zone"): entity_selector("zone")}, {k:color_rgb(v) if k == "color" else v for k,v in old.items() if k in ("name","color","person_entity","pickup_zone") and v is not None})

    async def async_step_caregiver_details(self, user_input=None):
        old = self._old()
        if user_input is not None:
            aliases = list(old.get("aliases", []))
            if old.get("name") and old["name"] != user_input["name"].strip():
                aliases.append(old["name"])
            self._put({"name": user_input["name"], "aliases": aliases, "calendar": user_input.get("calendar"), "color": color_hex(user_input.get("color")), "person_entity": user_input.get("person_entity")})
            return await self.async_step_menu()
        return self._form("caregiver_details", {vol.Required("name"): str, vol.Optional("calendar"): entity_selector("calendar"), vol.Optional("color"): selector.ColorRGBSelector(), vol.Optional("person_entity"): entity_selector("person")}, {k:color_rgb(v) if k == "color" else v for k,v in old.items() if k in ("name","calendar","color","person_entity") and v is not None})

    def _notify_choices(self, current=None):
        services = self.hass.services.async_services().get("notify", {})
        options = sorted("notify." + key for key in services
                         if key not in ("notify", "send_message", "persistent_notification"))
        if current and current not in options:
            options.append(current)
        return selector.SelectSelector(selector.SelectSelectorConfig(
            options=options, mode=selector.SelectSelectorMode.DROPDOWN, custom_value=False))

    async def async_step_notifications(self, user_input=None):
        """One native form with expandable sections, retaining existing notification semantics."""
        schema, suggested, labels = {}, {}, {}
        flags = ("notify_departure", "notify_changes", "notify_conflicts", "live_travel")
        people = self.draft["caregivers"]
        for index, person in enumerate(people):
            key = f"caregiver_{index}"
            labels[key] = person["name"]
            service = person.get("notify_service")
            fields = {
                vol.Optional("notify_service"): self._notify_choices(service),
                vol.Required("notify_time", default="07:00"): str,
                **{vol.Optional(flag, default=False): selector.BooleanSelector() for flag in flags},
            }
            schema[vol.Required(key)] = section(vol.Schema(fields), {"collapsed": True})
            suggested[key] = {"notify_time": person.get("notify_time", "07:00"),
                              **{flag: person.get(flag, False) for flag in flags}}
            if service:
                suggested[key]["notify_service"] = service
        service = self.draft.get("open_notify_service")
        schema[vol.Required("common")] = section(vol.Schema({
            vol.Optional("notify_service"): self._notify_choices(service),
            vol.Required("notify_time", default="07:00"): str,
            vol.Optional("notify_dashboard"): str,
        }), {"collapsed": True})
        suggested["common"] = {
            "notify_time": self.draft.get("open_notify_time", "07:00"),
            "notify_dashboard": self.draft.get("notify_dashboard", ""),
        }
        if service:
            suggested["common"]["notify_service"] = service
        error = None
        if user_input is not None:
            try:
                updates = []
                for index, person in enumerate(people):
                    values = user_input[f"caregiver_{index}"]
                    updates.append({
                        "notify_service": notification_service(values.get("notify_service")),
                        "notify_time": notification_time(values["notify_time"]),
                        **{flag: values.get(flag, False) for flag in flags},
                    })
                common = user_input["common"]
                common_update = {
                    "open_notify_service": notification_service(common.get("notify_service")),
                    "open_notify_time": notification_time(common["notify_time"]),
                    "notify_dashboard": common.get("notify_dashboard", ""),
                }
            except (ValidationError, vol.Invalid, ValueError, TypeError, KeyError) as err:
                error = str(err) if isinstance(err, ValidationError) and str(err) in ("invalid_notification_time", "invalid_notification_service") else "invalid_notification_time"
                suggested = user_input
            else:
                for person, update in zip(people, updates):
                    _LOGGER.debug("[NOTIFY] Config recipient=%s previous_local=%s saved_local=%s", person["id"], person.get("notify_time"), update["notify_time"])
                    person.update(update)
                _LOGGER.debug("[NOTIFY] Config open pickups previous_local=%s saved_local=%s", self.draft.get("open_notify_time"), common_update["open_notify_time"])
                self.draft.update(common_update)
                return await self.async_step_menu()
        return self.async_show_form(
            step_id="notifications",
            data_schema=self.add_suggested_values_to_schema(vol.Schema(schema), suggested),
            description_placeholders=labels,
            errors={"base": error} if error else {},
        )

    async def async_step_route_details(self, user_input=None):
        old = self._old()
        if user_input is not None:
            self._put(user_input)
            return await self.async_step_menu()
        return self._form("route_details", {vol.Required("name"): str, vol.Required("sensor"): entity_selector("sensor")}, {k:v for k,v in old.items() if k in ("name","sensor")})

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
