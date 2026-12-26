import shlex
import unittest
from unittest import mock

import cleaner as c

R = c.MAIN


class CleanerTest(unittest.TestCase):
    def test_scan_parsing(self):
        files = c.parse_scan(f"10 {R}/My Folder/a b.mp4/\n5 {R}/.hidden/x\ny.jpg/\n{c.END} 2\n")
        self.assertEqual(files, {f"{R}/My Folder/a b.mp4": 10, f"{R}/.hidden/x\ny.jpg": 5})

    def test_truncated_scan_is_rejected(self):
        with self.assertRaises(c.AdbError):
            c.parse_scan(f"10 {R}/a.mp4/\n")

    def test_index_totals_and_removal(self):
        ix = c.Index({f"{R}/A/1.mp4": 10, f"{R}/A/B/2.jpg": 30, f"{R}/AB/3.txt": 1})
        self.assertEqual((ix.total[f"{R}/A"], ix.direct[f"{R}/A"], ix.total[R]), (40, 10, 41))
        self.assertEqual(ix.direct.most_common(1)[0][0], f"{R}/A/B")
        self.assertEqual(ix.without({f"{R}/A"}).files, {f"{R}/AB/3.txt": 1})

    def test_protected_paths(self):
        for p in ("", "/", "/data/x", "/storage", "/storage/emulated", "/storage/12AB-34CD", "/storage/self/primary/a", R, R + "/", f"{R}/Android", f"{R}/Android/data", f"{R}/A/../.."):
            self.assertFalse(c.can_delete(p), p)
        for p in (f"{R}/DCIM/a.jpg", f"{R}/Android/data/com.x", "/storage/12AB-34CD/f"):
            self.assertTrue(c.can_delete(p), p)

    def test_scan_missing_most_files_is_rejected(self):
        with self.assertRaises(c.AdbError):
            c.parse_scan(f"10 {R}/a.mp4/\n{c.END} 5000\n")

    def test_delete_quotes_each_path_as_one_word(self):
        paths = [f"{R}/My Folder/it's $(reboot); x", f"{R}/b"]
        with mock.patch.object(c, "adb", return_value=(0, "Y\nY\nN\nN\n", "")) as adb:
            self.assertEqual(c.delete("S", paths), {p: "" for p in paths})
        script = adb.call_args.args[3]
        self.assertEqual(shlex.split(script.split("; for p in", 1)[0])[2:], paths)

    def test_delete_reports_each_failure(self):
        a, b, x = f"{R}/a", f"{R}/b", f"{R}/Android"
        with mock.patch.object(c, "adb", return_value=(0, "Y\nN\nY\nN\n", "")) as adb:
            result = c.delete("S", [a, b, x])
        self.assertTrue(all(result[p] for p in (a, b, x)))
        self.assertNotIn(x + " ", adb.call_args.args[3])

    def test_interrupted_delete_raises(self):
        with mock.patch.object(c, "adb", return_value=(1, "Y\n", "")), self.assertRaises(c.AdbError):
            c.delete("S", [f"{R}/a"])

    def test_batches_keep_every_path_under_limit(self):
        paths = [f"{R}/{i:05d}.webp" for i in range(5000)]
        groups = list(c.batches(paths, 20000))
        self.assertEqual([p for g in groups for p in g], paths)
        self.assertTrue(all(sum(len(p) + 1 for p in g) <= 20000 for g in groups))

    def test_inside(self):
        self.assertTrue(c.inside(f"{R}/A/b/c", {f"{R}/A"}))
        self.assertFalse(c.inside(f"{R}/AB/c", {f"{R}/A", f"{R}/AB/c"}))

    def phone(self, *names):
        return c.Phone("S", c.Index({f"{R}/{n}": 10 for n in names}), 0, 0, {}, 200)

    def test_delete_all_walks_folders_in_batches(self):
        phone, calls, seen = self.phone(*(f"A/B/{i}.jpg" for i in range(50)), "AB/keep.jpg", "x.mp4"), [], []

        def fake(_, batch):
            calls.append(batch)
            return dict.fromkeys(batch, "")
        with mock.patch.object(c, "delete", fake):
            gone, failed, note = c.delete_all(phone, [f"{R}/A", f"{R}/A/B", f"{R}/x.mp4"],
                                              lambda done, total: seen.append((done, total)))
        self.assertEqual((failed, note, calls[-1]), ({}, "", [f"{R}/A"]))
        self.assertEqual(phone.index.without(gone).files, {f"{R}/AB/keep.jpg": 10})
        self.assertEqual((seen[0], seen[-1]), ((0, 51), (51, 51)))
        self.assertGreater(len(seen), 5)

    def test_delete_all_stops_and_keeps_what_was_not_deleted(self):
        phone, calls = self.phone(*(f"A/{i}.jpg" for i in range(50))), []

        def fake(_, batch):
            calls.append(batch)
            return dict.fromkeys(batch, "")
        with mock.patch.object(c, "delete", fake):
            gone, _, note = c.delete_all(phone, [f"{R}/A"], stopped=lambda: len(calls) == 2)
        self.assertTrue(note)
        self.assertEqual(gone, set(calls[0] + calls[1]))
        self.assertNotIn(f"{R}/A", gone)

    def test_delete_all_reports_lost_cable_and_refused_folder(self):
        phone = self.phone("A/1.jpg")
        with mock.patch.object(c, "delete", side_effect=c.AdbError("x")):
            self.assertTrue(c.delete_all(phone, [f"{R}/A"])[2])
        with mock.patch.object(c, "delete", lambda _, batch: dict.fromkeys(batch, "no")):
            self.assertEqual(c.delete_all(phone, [f"{R}/A"]), (set(), {f"{R}/A": "no"}, ""))

    def test_scan_roots(self):
        roots = c.scan_roots("Users:\n\tUserInfo{0:Owner:4c13} running\n\tUserInfo{10:Work:30}\n",
                             "emulated\nself\n12AB-34CD\nsdcard1\n")
        self.assertEqual(roots, ["/storage/emulated/0", "/storage/emulated/10", "/storage/emulated/95",
                                 "/storage/emulated/999", "/storage/12AB-34CD", "/storage/sdcard1"])

    def test_persian_numbers(self):
        self.assertEqual((c.fa(170000), c.human(0), c.human(1536 * 1024)), ("۱۷۰٬۰۰۰", "۰ بایت", "۱٫۵ مگ"))

    def test_devices(self):
        text = "List of devices attached\nABC device product:x model:SM_A226B\nDEF unauthorized\n"
        self.assertEqual(c.parse_devices(text), [("ABC", "device", "SM A226B"), ("DEF", "unauthorized", "")])

    def test_apps(self):
        text = 'x: 1\nPackage Names: ["a","b"]\nApp Sizes: [1,2]\nApp Data Sizes: [10,20]\nCache Sizes: [3,4]\n'
        self.assertEqual(c.parse_apps(text), {"a": (11, 10, 3), "b": (22, 20, 4)})
        self.assertEqual(c.parse_apps("Can't find service"), {})


if __name__ == "__main__":
    unittest.main()
