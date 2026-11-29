import unittest

from scripts.baseline_radamsa import extract_signature


class AsanSignatureTests(unittest.TestCase):
    def test_address_changes_do_not_create_new_signature(self):
        first = """==1==ERROR: AddressSanitizer: stack-buffer-overflow on address 0xaaa
    #3 0x1 in insert_record target/insert.c:9
"""
        second = """==2==ERROR: AddressSanitizer: stack-buffer-overflow on address 0xbbb
    #3 0x2 in insert_record target/insert.c:9
"""
        self.assertEqual(extract_signature(first), extract_signature(second))
        self.assertEqual(extract_signature(first), "stack-buffer-overflow|target/insert.c:9")


if __name__ == "__main__":
    unittest.main()
