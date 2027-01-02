"""The home screen's pages of adlerOS's own apps: by kind on a new install, as
they were where somebody arranged them, and back again exactly."""
import json

from world import DATA, World

from core.settings import load_settings
from features.home import BUILTIN_PINS, own_apps

DAY = ["adleros:today", "adleros:mail"]


class HomePages(World):
    def has(self, **settings):
        (DATA / "settings.json").write_text(json.dumps(settings))

    def home(self):
        status, body = self.get("/api/apps")
        self.assertEqual(status, 200)
        return body["homePages"], body["homeBefore"], body["order"]

    def change(self, wants=200, **body):
        status, said = self.post("/api/settings", body)
        self.assertEqual(status, wants, said)

    def test_a_new_install_has_them_by_kind_and_keeps_them(self):
        self.has()
        self.assertEqual(self.home(), ("kind", False, {}))
        self.change(order={"adleros-day": DAY})  # a first drag doesn't make it an old one
        self.assertEqual(self.home(), ("kind", False, {"adleros-day": DAY}))

    def test_one_arranged_by_hand_waits_to_be_asked(self):
        for by_hand in ({"order": {"adleros": ["adleros:music"]}}, {"placed": {"x": "media"}},
                        {"folders": {"a": {"name": "Folder", "collection": "media", "apps": ["x"]}}}):
            self.has(**by_hand)
            self.assertEqual(self.home()[:2], ("before", False))
            self.assertEqual({k: load_settings()[k] for k in by_hand}, by_hand)

    def test_arranged_and_put_back_exactly(self):
        order = {"adleros": ["adleros:music", "adleros:files"], "media": [], "life": []}
        self.has(order=order, dock=["adleros:mail"], dockSeeded=2)
        self.home()
        was = load_settings()
        self.change(arrange={"adleros-day": DAY, "adleros-life": ["adleros:hass"]})
        self.assertEqual(self.home(), ("kind", True, {"media": [], "life": [], "adleros-day": DAY, "adleros-life": ["adleros:hass"]}))
        self.assertEqual(load_settings()["dock"], was["dock"])
        self.change(arrange=None)
        self.assertEqual(self.home(), ("before", False, order))
        self.assertEqual({**load_settings(), "homeBefore": None}, {**was, "homeBefore": None})
        self.change(wants=409, arrange=None)

    def test_twice_still_leads_back_to_the_one_by_hand(self):
        order = {"adleros": ["adleros:music"]}
        self.has(order=order)
        for n in range(15):
            self.change(arrange={"adleros-day": DAY if n % 2 else DAY[::-1]})
        self.change(arrange={"adleros-day": DAY[::-1]})  # the same again keeps nothing new
        self.assertEqual(len(load_settings()["homeBefore"]), 10)
        for _ in range(10):
            self.change(arrange=None)
        self.assertEqual(self.home(), ("before", False, order))

    def test_what_changed_elsewhere_since_stays(self):
        self.has(order={"adleros": ["adleros:music"]})
        self.change(arrange={"adleros-day": DAY})
        self.change(order={"media": []})
        self.change(arrange=None)
        self.assertEqual(self.home()[2], {"adleros": ["adleros:music"], "media": []})

    def test_only_its_own_apps_on_its_own_pages(self):
        for wrong in ({}, [], "kind", {"media": DAY}, {"adleros-day": ["nobody"]}, {"adleros-day": "x"}, {"adleros-day": [1]},
                      {"adleros-day": DAY, "adleros": DAY}):
            self.change(wants=400, arrange=wrong)
        self.change(wants=400, arrange=None, order={"adleros-day": DAY})
        self.assertFalse(load_settings().get("homeBefore"))

    def test_every_page_fits_with_widgets(self):
        pages = {}
        for a in own_apps():
            pages.setdefault(a["page"], []).append(a["id"])
        self.assertEqual(sum(map(len, pages.values())), len(BUILTIN_PINS))
        for page, apps in pages.items():
            self.assertTrue(4 <= len(apps) <= 12, f"{page} has {len(apps)}")
