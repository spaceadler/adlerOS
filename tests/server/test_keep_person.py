"""More of a person's page: what names them and where you meet, a gift's task
once for each birthday, and notes to calls. Nobody in it exists."""
import datetime as dt
import json
import shutil
from unittest import mock

from world import DATA, DIALLED, HERE, MIRA, PHOTOS, STORAGE, World, Y, at, away, calls, card, carddav, more_events, event, people, places, utc

from features import gifts, notes, person_page, tasks
from features.links import links_of
from features.suggest_kinds import Away

HARM = '<img src=x onerror="alert(1)">'


def note(path, text):
    f = STORAGE / "Notes" / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    return f


def book(*more):
    """Cards more than there are."""
    file = STORAGE / "Contacts" / "people.vcf"
    file.write_text(file.read_text() + "".join(f"BEGIN:VCARD\r\nVERSION:3.0\r\nUID:{uid}\r\nFN:{name}\r\n{rest}END:VCARD\r\n" for uid, name, rest in more), newline="")
    carddav._carddav.update(key=None)
    people.forget()


class Named(World):
    def setUp(self):
        super().setUp()
        (STORAGE / "Notes").mkdir()
        saved = mock.patch.object(notes, "load_settings", lambda: {"vaults": ["/user/Notes"]})
        saved.start()
        self.addCleanup(saved.stop)

    def part(self, which, who):
        status, got = self.get(f"/api/keep/person/{which}", id=who)
        self.assertEqual(status, 200, got)
        return got

    def test_notes_by_the_whole_name_or_the_first_when_its_only_theirs(self):
        note("a.md", "Talked to Mira Falk about boats")
        note("b.md", "x\nMira said hi\ny")
        note("c.md", "the word mira in small letters, and admiral")
        note("d.md", "Lena came by")
        got = self.part("notes", card("Mira Falk"))
        self.assertEqual({(i["title"], i["line"], i["whole"]) for i in got["items"]}, {("a", "Talked to Mira Falk about boats", True), ("b", "Mira said hi", False)})
        self.assertEqual(got["words"], ["mira falk", "mira"])
        self.assertEqual(self.part("notes", card("Lena Ott"))["items"], [], "two have that first name")

    def test_a_longer_name_is_whose_it_is(self):
        book(("card-solo", "Nils", ""), ("card-long", "Nils Berg", ""))
        note("a.md", "Nils Berg was there")
        self.assertEqual(self.part("notes", card("Nils"))["items"], [])
        self.assertEqual(len(self.part("notes", card("Nils Berg"))["items"]), 1)

    def test_a_name_two_have_is_nobodys(self):
        book(("card-two", "Mira Falk", ""))
        note("a.md", "Mira Falk")
        one = [c["id"] for c in carddav.carddav_state()[1] if c["name"] == "Mira Falk"][0]
        self.assertEqual(self.part("notes", one), {"name": "Mira Falk", "words": [], "items": [], "total": 0, "all": True})

    def test_locked_parts_are_left_out_and_not_hinted_at(self):
        note("Journal/Open/2020-01-02.md", "---\nx: Mira Falk\n---\nWith Mira Falk at the lake")
        note("Journal/Shut/2020-01-03.md", "Secret about Mira Falk")
        note("Journal/Shut/.journal-lock.json", "{}")
        note("Elsewhere/Shut/a.md", "Secret too, Mira Falk")
        note("Elsewhere/Shut/.journal-lock.json", "not even json")
        mira = card("Mira Falk")
        entries, found = self.part("entries", mira), self.part("notes", mira)
        self.assertEqual([(e["title"], e["line"], e["day"]) for e in entries["items"]], [("2020-01-02", "With Mira Falk at the lake", "2020-01-02")])
        self.assertEqual((entries["total"], found["total"], found["items"]), (1, 0, []))
        self.assertNotIn("Secret", json.dumps([entries, found]))

    def test_an_entry_isnt_a_note_too(self):
        note("Journal/Open/2020-01-02.md", "Mira Falk")
        self.assertEqual(self.part("notes", card("Mira Falk"))["total"], 0)

    def test_a_long_look_says_it_isnt_all(self):
        note("a.md", "Mira Falk")
        with mock.patch.object(person_page, "PATIENCE", -1):
            got = self.part("notes", card("Mira Falk"))
        self.assertEqual((got["items"], got["all"]), ([], False))

    def test_papers_by_the_whole_name_in_quotes(self):
        asked = []

        def paperless(path, query=None, **_):
            asked.append(query["query"])
            return {"count": 30, "results": [{"id": 5, "title": HARM, "created": "2020-02-03"}]}
        book(("card-odd", 'Ann" OR title:"x', ""))
        with mock.patch.object(person_page, "paperless_json", paperless):
            got = self.part("papers", card("Mira Falk"))
            self.part("papers", card('Ann" OR title:"x'))
        self.assertEqual((got["total"], got["items"]), (30, [{"id": 5, "title": HARM, "day": "2020-02-03"}]))
        self.assertEqual(asked, ['"mira falk"', '"ann or title x"'])

    def test_away_is_named(self):
        away.add("paperless")
        self.assertEqual(self.get("/api/keep/person/papers", id=card("Mira Falk")), (502, {"error": "Documents said 503.", "code": 503}))

    def test_nobody_and_no_such_part(self):
        self.assertEqual(self.get("/api/keep/person/notes", id="nobody")[0], 404)
        self.assertEqual(self.get("/api/keep/person/secrets", id=card("Mira Falk"))[0], 400)


class Meeting(World):
    def meet(self, who="Mira Falk"):
        return self.get("/api/keep/person/meet", id=card(who))

    def stay(self, place, day, start, stop):
        with places.opened() as db:
            db.execute("INSERT INTO stays VALUES (?, ?, ?, 0)", (at(day, start), at(day, stop), place))

    def test_two_days_make_a_habit(self):
        more_events(event("ev-m2", "Tea with Mira", f"{Y}0601T120000", f"{Y}0601T130000"), event("ev-m3", "Tea with Mira Falk", f"{Y}0602T120000", f"{Y}0602T130000"))
        self.stay(3, f"{Y}-06-01", "11:00", "14:00")
        self.stay(3, f"{Y}-06-02", "11:00", "14:00")
        self.stay(1, f"{Y}-06-02", "15:00", "16:00")
        status, got = self.meet()
        self.assertEqual((status, got["places"]), (200, [{"id": 3, "name": "Corner bakery", "town": "Lucerne", "days": 2, "last": f"{Y}-06-02"}]))

    def test_a_hidden_place_is_never_one(self):
        more_events(event("ev-m2", "Tea with Mira", f"{Y}0601T120000", f"{Y}0601T130000"), event("ev-m3", "Tea with Mira", f"{Y}0602T120000", f"{Y}0602T130000"))
        for day in (f"{Y}-06-01", f"{Y}-06-02"):
            self.stay(2, day, "11:00", "14:00")
        self.assertEqual(self.meet()[1]["places"], [])

    def test_a_photo_counts_only_where_you_were(self):
        def shot(n, day, lat):
            return {"id": f"{n:08d}-2222-4222-8222-222222222222", "type": "IMAGE", "fileCreatedAt": utc(day, "12:00"), "localDateTime": f"{day}T12:00:00.000Z", "people": [{"id": MIRA, "name": "Mira Falk"}], "exifInfo": {"latitude": lat, "longitude": 8.3}}
        for day in (f"{Y}-08-01", f"{Y}-08-02"):
            self.stay(3, day, "11:00", "14:00")
        for lat, many in ((47.0, 1), (48.0, 0), (None, 0)):  # there; sent from far away; doesn't say
            with mock.patch("world.PHOTOS", PHOTOS + [shot(90, f"{Y}-08-01", lat), shot(91, f"{Y}-08-02", lat)]):
                self.assertEqual(len(self.meet()[1]["places"]), many, lat)

    def test_gallery_away_is_named(self):
        away.add("immich")
        self.assertEqual(self.meet()[1]["away"], ["Gallery"])


class Gifts(World):
    def setUp(self):
        super().setUp()
        book(("card-ida", "Ida Holm", "BDAY:1990-03-20\r\n"), ("card-leap", "Leo Leap", "BDAY:1992-02-29\r\n"), ("card-new", "Nia Newyear", "BDAY:--0103\r\n"))
        self.project = tasks.tasks_read("projects", {})["projects"][0]["id"]
        self.day = mock.patch.object(gifts, "now", lambda: self.at)
        self.day.start()
        self.addCleanup(self.day.stop)
        self.on("2030-01-10")

    def on(self, day, time="12:00"):
        self.at = dt.datetime.fromisoformat(f"{day}T{time}").replace(tzinfo=HERE)

    def switch(self, name, on=True):
        return self.post("/api/keep/gift", {"id": card(name), "on": on, "project": self.project})

    def tasks(self):
        return [t for t in tasks.tasks_local()["tasks"] if t["title"].startswith("A gift")]

    def test_once_and_never_again_when_its_deleted(self):
        self.assertEqual(self.switch("Ida Holm")[1]["makes"], "2030-03-06")
        for day in ("2030-01-10", "2030-03-05"):
            self.on(day, "23:59")
            gifts.gifts_look()
            self.assertEqual(self.tasks(), [])
        self.on("2030-03-06", "00:00")
        gifts.gifts_look()
        gifts.gifts_look()
        one, = self.tasks()
        self.assertEqual((one["title"], one["description"], one["due"], one["project"]), ("A gift for Ida Holm", "Ida Holm's birthday is on 20 March.", "2030-03-19T22:59:00Z", self.project))
        self.assertEqual([(x["kind"], x["title"]) for x in links_of("task", one["id"])], [("person", "Ida Holm")])
        tasks.tasks_write({"action": "task-delete", "id": one["id"]})
        self.switch("Ida Holm", False)
        self.switch("Ida Holm")
        for day in ("2030-03-07", "2030-03-20", "2030-03-21", "2030-08-01"):
            self.on(day)
            gifts.gifts_look()
        self.assertEqual(self.tasks(), [])
        self.on("2031-03-10")
        gifts.gifts_look()
        self.assertEqual(len(self.tasks()), 1)

    def test_only_who_its_on_for(self):
        self.on("2030-03-10")
        gifts.gifts_look()
        self.assertEqual(self.tasks(), [])
        self.switch("Ida Holm")
        self.switch("Ida Holm", False)
        gifts.gifts_look()
        self.assertEqual(self.tasks(), [])

    def test_a_corrected_birthday_isnt_another_one(self):
        self.switch("Ida Holm")
        self.on("2030-03-10")
        gifts.gifts_look()
        file = STORAGE / "Contacts" / "people.vcf"
        file.write_text(file.read_text().replace("1990-03-20", "1990-03-22"), newline="")
        carddav._carddav.update(key=None)
        gifts.gifts_look()
        self.assertEqual(len(self.tasks()), 1)

    def test_leap_days_and_the_new_year(self):
        self.assertEqual(self.switch("Leo Leap")[1]["birthday"], "2030-02-28")
        self.assertEqual(gifts.upcoming("1992-02-29", dt.date(2032, 2, 1)), dt.date(2032, 2, 29))
        self.assertEqual(self.switch("Nia Newyear")[1]["birthday"], "2031-01-03")
        self.on("2030-12-20")
        gifts.gifts_look()
        self.assertEqual([t["due"][:10] for t in self.tasks()], ["2031-01-02"])
        self.on("2031-01-02")
        gifts.gifts_look()
        self.assertEqual(len(self.tasks()), 1)

    def test_nobody_who_died_or_is_archived(self):
        self.switch("Ida Holm")
        self.on("2030-03-10")
        with mock.patch.object(gifts, "gone", lambda: {card("Ida Holm")}):
            gifts.gifts_look()
            self.assertEqual(self.switch("Ida Holm")[0], 400)
        self.assertEqual(self.tasks(), [])

        def unknown():
            raise Away("monica: didn't answer")
        with mock.patch.object(gifts, "gone", unknown):
            gifts.gifts_keep()  # can't be told: later
            self.assertEqual(self.switch("Ida Holm")[0], 502)
        self.assertEqual(self.tasks(), [])
        gifts.gifts_look()
        self.assertEqual(len(self.tasks()), 1)

    def test_tasks_not_answering(self):
        self.switch("Ida Holm")
        self.on("2030-03-10")
        with mock.patch.object(gifts, "tasks_read", mock.Mock(side_effect=OSError("away"))):
            gifts.gifts_keep()
        self.assertIsNone(self.get("/api/keep/gift", id=card("Ida Holm"))[1]["made"], "nothing was asked yet, so it's tried again")
        with mock.patch.object(gifts, "tasks_write", mock.Mock(side_effect=TimeoutError())) as write:
            gifts.gifts_keep()
            gifts.gifts_keep()
            self.assertEqual(write.call_count, 1, "it may be there, so it's never asked twice")
        gifts.gifts_look()
        self.assertEqual(self.tasks(), [])
        self.assertEqual(self.get("/api/keep/gift", id=card("Ida Holm"))[1]["made"]["sure"], False)

    def test_a_project_thats_gone_makes_nothing(self):
        self.switch("Ida Holm")
        self.on("2030-03-10")
        with mock.patch.object(gifts, "tasks_read", lambda *_: {"projects": []}):
            gifts.gifts_look()
        self.assertEqual(self.tasks(), [])
        self.assertIsNone(self.get("/api/keep/gift", id=card("Ida Holm"))[1]["made"])

    def test_what_cant_be_switched_on(self):
        self.assertEqual(self.switch("Mira Falk"), (400, {"error": "There's no birthday on their page yet."}))
        self.assertEqual(self.post("/api/keep/gift", {"id": card("Ida Holm"), "on": True, "project": "none"})[0], 400)
        self.assertEqual(self.post("/api/keep/gift", {"id": "nobody", "on": True, "project": self.project})[0], 404)
        self.assertEqual(self.post("/api/keep/gift", {"id": ["x"], "on": True})[0], 404)
        self.assertEqual(self.get("/api/keep/gift", id=card("Mira Falk")), (200, {"birthday": None, "on": False}))

    def test_a_contact_thats_gone(self):
        self.switch("Ida Holm")
        self.on("2030-03-10")
        shutil.rmtree(STORAGE / "Contacts")
        carddav._carddav.update(key=None)
        people.forget()
        gifts.gifts_keep()
        self.assertEqual(self.tasks(), [])


class Calls(World):
    ONE = {"at": DIALLED[0]["at"], "number": DIALLED[0]["number"]}

    def test_written_changed_and_taken_away(self):
        self.assertEqual(self.post("/api/keep/calls", {**self.ONE, "text": f" {HARM} "}), (200, {"was": ""}))
        self.assertEqual(self.post("/api/keep/calls", {**self.ONE, "text": "Two"}), (200, {"was": HARM}))
        self.assertEqual(self.get("/api/keep/calls")[1]["notes"], [{"at": self.ONE["at"] // 1000 * 1000, "number": self.ONE["number"], "text": "Two"}])
        self.assertEqual(self.post("/api/keep/calls", {**self.ONE, "text": " "}), (200, {"was": "Two"}))
        self.assertEqual(self.get("/api/keep/calls")[1]["notes"], [])

    def test_on_the_page_of_who_has_the_number(self):
        self.dialled()
        for d in DIALLED[:3]:
            self.post("/api/keep/calls", {"at": d["at"], "number": d["number"], "text": d["number"]})
        calls.forget()  # Recents cleared
        self.assertEqual([n["text"] for n in self.get("/api/keep/calls", id=card("Mira Falk"))[1]["notes"]], ["0795550101", "+41795550101"])
        self.assertEqual(self.get("/api/keep/calls", id=card("Toni Sample"))[1]["notes"], [])
        book(("card-two", "Somebody Else", "TEL:+41795550101\r\n"))
        self.assertEqual(self.get("/api/keep/calls", id=card("Mira Falk"))[1]["notes"], [], "two have that number")

    def test_what_makes_no_sense(self):
        for bad in ({"at": "1", "number": "1", "text": "x"}, {"at": True, "number": "1", "text": "x"}, {"at": 5, "number": "", "text": "x"}, {"at": 5, "number": ["1"], "text": "x"}, {"at": 5, "number": "1", "text": "x" * 5001}, {"at": 5, "number": "1"}):
            self.assertEqual(self.post("/api/keep/calls", bad)[0], 400, bad)
        self.assertEqual(self.get("/api/keep/calls")[1]["notes"], [])

    def test_only_yours_to_read(self):
        self.post("/api/keep/calls", {**self.ONE, "text": "x"})
        self.assertEqual((DATA / "call-notes.db").stat().st_mode & 0o777, 0o600)
