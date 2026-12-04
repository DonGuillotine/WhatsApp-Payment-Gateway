import re
import unittest
from pathlib import Path

REQUIREMENTS = Path(__file__).resolve().parent.parent / 'requirements.txt'

# Lowest versions that carry the fixes for the advisories this repository tracks.
# certifi: GHSA-6q48-6c7w-9gw2 / PYSEC-2026-4320
# urllib3: GHSA-2xpw-w6gg-jr37 and the related 2026 advisories
FIXED_MINIMUMS = {
    'certifi': (2026, 10, 18),
    'urllib3': (2, 6, 0),
}

REQUIREMENT_RE = re.compile(r'^([A-Za-z0-9_.-]+)\s*==\s*([^;,\s]+)$')


def version_tuple(version):
    parts = []
    for piece in version.split('.'):
        digits = re.match(r'\d+', piece)
        parts.append(int(digits.group()) if digits else 0)
    return tuple(parts)


def pinned_versions():
    versions = {}
    for raw_line in REQUIREMENTS.read_text(encoding='utf-8').splitlines():
        line = raw_line.split('#', 1)[0].strip()
        if not line:
            continue
        match = REQUIREMENT_RE.match(line)
        if match:
            versions[match.group(1).lower()] = version_tuple(match.group(2))
    return versions


class DependencyVersionTests(unittest.TestCase):
    def test_advisory_fixed_versions_are_pinned(self):
        versions = pinned_versions()
        for package, minimum in FIXED_MINIMUMS.items():
            with self.subTest(package=package):
                self.assertIn(package, versions, f'{package} must stay a pinned dependency')
                self.assertGreaterEqual(
                    versions[package], minimum,
                    f'{package} must be pinned at {minimum} or newer to include the security fix',
                )


if __name__ == '__main__':
    unittest.main()
