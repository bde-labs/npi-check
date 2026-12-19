import io
import random
import subprocess
import unittest
from pathlib import Path

import hygiene
from npi_check import cli

ROOT = Path(__file__).resolve().parent.parent


def oracle(nine):
    total = 0
    for index, char in enumerate(reversed('80840' + nine)):
        product = int(char) * (2 if index % 2 == 0 else 1)
        total += product // 10 + product % 10
    return total


class Tests(unittest.TestCase):
    def run_cli(self, args, reader):
        out, err = io.StringIO(), io.StringIO()
        status = cli.main(args, out, err, reader)
        return status, out.getvalue(), err.getvalue()

    def payload(self, data, expected, status=1):
        self.assertEqual(self.run_cli(['file'], lambda path: ('file', data)),
                         (status, expected + '\n', ''))

    def no_read(self, path):
        self.fail('reader called')

    def test_no_args_usage(self):
        self.assertEqual(self.run_cli([], self.no_read), (2, '', cli.USAGE))

    def test_two_paths_usage(self):
        self.assertEqual(self.run_cli(['a', 'b'], self.no_read), (2, '', cli.USAGE))

    def test_unknown_flag_usage(self):
        self.assertEqual(self.run_cli(['--json'], self.no_read), (2, '', cli.USAGE))

    def test_usage_hides_newline(self):
        self.assertEqual(self.run_cli(['a\nb'], self.no_read), (2, '', cli.USAGE))

    def test_help_short(self):
        self.assertEqual(self.run_cli(['-h'], self.no_read), (0, cli.HELP, ''))

    def test_help_long(self):
        self.assertEqual(self.run_cli(['--help'], self.no_read), (0, cli.HELP, ''))

    def test_help_with_extra_is_usage(self):
        self.assertEqual(self.run_cli(['-h', 'a'], self.no_read), (2, '', cli.USAGE))

    def test_filename_dash_is_read(self):
        seen = []
        def reader(path):
            seen.append(path)
            return 'file', b'1234567893\n'
        self.assertEqual(self.run_cli(['-'], reader), (0, 'npi 1234567893\n', ''))
        self.assertEqual(seen, ['-'])

    def test_dash_n_is_not_opened(self):
        self.assertEqual(self.run_cli(['-n'], self.no_read), (2, '', cli.USAGE))

    def test_missing_path_unreadable(self):
        def reader(path):
            raise OSError()
        self.assertEqual(self.run_cli(['missing'], reader), (1, 'error unreadable\n', ''))

    def test_directory_unreadable(self):
        self.assertEqual(self.run_cli([str(ROOT / 'samples')], cli.read_file), (1, 'error unreadable\n', ''))

    def test_symlink_not_followed(self):
        self.assertEqual(self.run_cli(['x'], lambda p: ('symlink', b'1234567893')), (1, 'error symlink\n', ''))

    def test_no_trailing_lf_passes(self): self.payload(b'1234567893', 'npi 1234567893', 0)
    def test_sixty_five_bytes_too_large(self): self.payload(b'1' * 65, 'error too-large')
    def test_sixty_four_digits_bad_length(self): self.payload(b'1' * 64, 'error bad-length')
    def test_sixty_four_letters_bad_char(self): self.payload(b'A' * 64, 'error bad-char')
    def test_sixty_five_letters_too_large(self): self.payload(b'A' * 65, 'error too-large')
    def test_ten_digits_and_one_lf_passes(self): self.payload(b'1234567893\n', 'npi 1234567893', 0)
    def test_sixty_four_digits_and_lf_too_large(self): self.payload(b'1' * 64 + b'\n', 'error too-large')
    def test_empty_bad_length(self): self.payload(b'', 'error bad-length')
    def test_lone_lf_bad_length(self): self.payload(b'\n', 'error bad-length')
    def test_nine_digits_bad_length(self): self.payload(b'123456789\n', 'error bad-length')
    def test_eleven_digits_bad_length(self): self.payload(b'12345678930\n', 'error bad-length')
    def test_card_form_bad_length(self): self.payload(b'808401234567893\n', 'error bad-length')
    def test_letter_bad_char(self): self.payload(b'123456789A\n', 'error bad-char')
    def test_space_bad_char(self): self.payload(b'1234567893 \n', 'error bad-char')
    def test_hyphen_bad_char(self): self.payload(b'1234-567893\n', 'error bad-char')
    def test_plus_bad_char(self): self.payload(b'1234567893+\n', 'error bad-char')
    def test_fullwidth_digit_bad_char(self): self.payload('123456789３\n'.encode(), 'error bad-char')
    def test_crlf_bad_char(self): self.payload(b'1234567893\r\n', 'error bad-char')
    def test_two_lf_bad_char(self): self.payload(b'1234567893\n\n', 'error bad-char')
    def test_nine_and_letter_bad_char(self): self.payload(b'123456789X', 'error bad-char')
    def test_printed_example_passes(self): self.payload(b'1234567893\n', 'npi 1234567893', 0)
    def test_printed_sum_is_67(self): self.assertEqual(cli.payload_sum('123456789'), 67)
    def test_printed_bad_check(self): self.payload(b'1234567894\n', 'error bad-check')
    def test_zero_rule_passes(self): self.payload(b'1534567890\n', 'npi 1534567890', 0)
    def test_zero_rule_sum_is_70(self): self.assertEqual(cli.payload_sum('153456789'), 70)
    def test_zero_rule_wrong_digit(self): self.payload(b'1534567891\n', 'error bad-check')
    def test_leading_zero_passes(self): self.payload(b'0234567895\n', 'npi 0234567895', 0)
    def test_first_digit_seven_passes(self): self.payload(b'7234567890\n', 'npi 7234567890', 0)
    def test_all_zero_passes(self): self.payload(b'0000000006\n', 'npi 0000000006', 0)
    def test_all_nine_passes(self): self.payload(b'9999999995\n', 'npi 9999999995', 0)

    def test_product_10_splits(self):
        self.assertEqual(cli.payload_sum('000000005'), 25)
        self.payload(b'0000000055\n', 'npi 0000000055', 0)

    def test_product_18_splits(self):
        self.assertEqual(cli.payload_sum('000000009'), 33)
        self.payload(b'0000000097\n', 'npi 0000000097', 0)

    def test_plain_luhn_differs(self):
        self.assertNotEqual((cli.payload_sum('123456789') - 24 + 3) % 10, 0)
        self.payload(b'1234567893', 'npi 1234567893', 0)

    def test_prefix_oracle_matches(self):
        for nine in ('123456789', '153456789', '000000000', '999999999'):
            self.assertEqual(oracle(nine), cli.payload_sum(nine))

    def test_clean_sample(self):
        path = ROOT / 'samples/clean.txt'
        self.assertEqual(path.read_bytes(), b'1234567893\n')
        self.assertEqual(self.run_cli([str(path)], cli.read_file), (0, 'npi 1234567893\n', ''))

    def test_failing_sample(self):
        path = ROOT / 'samples/failing.txt'
        self.assertEqual(path.read_bytes(), b'1234567894\n')
        self.assertEqual(self.run_cli([str(path)], cli.read_file), (1, 'error bad-check\n', ''))

    def test_module_npi_check(self):
        result = subprocess.run(['python3', '-B', '-m', 'npi_check', 'samples/clean.txt'], cwd=ROOT, capture_output=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'npi 1234567893\n', b''))

    def test_module_npi_check_cli(self):
        result = subprocess.run(['python3', '-B', '-m', 'npi_check.cli', 'samples/failing.txt'], cwd=ROOT, capture_output=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b'error bad-check\n', b''))

    def test_help_is_two_lines(self):
        self.assertEqual(self.run_cli(['--help'], self.no_read), (0, 'usage: python3 -B -m npi_check FILE\nCheck one saved 10-digit identifier and print npi or error.\n', ''))

    def test_no_argparse(self):
        for path in (ROOT / 'npi_check').glob('*.py'):
            self.assertNotIn('argparse', path.read_text())

    def test_pyproject_metadata(self):
        text = (ROOT / 'pyproject.toml').read_text()
        for value in ('setuptools>=77', 'setuptools.build_meta', 'name = "npi-check"', 'version = "0.1.0"', 'requires-python = ">=3.9"', 'license = "MIT"', 'dependencies = []', 'description = "Check one saved 10-digit National Provider Identifier with the CMS no-prefix Luhn sum."', 'keywords = ["npi", "check-digit", "luhn", "identifier", "cms", "offline"]', 'readme = "README.md"', 'npi-check = "npi_check.cli:main"', 'Homepage = "https://github.com/bde-labs/npi-check"', 'Repository = "https://github.com/bde-labs/npi-check"', 'Issues = "https://github.com/bde-labs/npi-check/issues"', 'packages = ["npi_check"]'):
            self.assertIn(value, text)

    def test_readme_opens_with_problem(self):
        self.assertEqual(next(line for line in (ROOT / 'README.md').read_text().splitlines() if line.strip()), 'A 10-digit National Provider Identifier still needs the CMS constant 24, because ordinary Luhn rejects the published example.')

    def test_samples_are_lf_only(self):
        for name in ('clean.txt', 'failing.txt'):
            data = (ROOT / 'samples' / name).read_bytes()
            data.decode('ascii')
            self.assertTrue(data.endswith(b'\n') and not data.endswith(b'\n\n'))
            self.assertNotIn(b'\r', data)

    def test_hygiene_real_tree(self): self.assertTrue(hygiene.scan(str(ROOT)))

    def test_hygiene_skip_git_directory(self):
        self.assertEqual(hygiene.classify('.git', False, True, False, self.no_read_zero), 'skip')

    def test_hygiene_skip_git_file(self):
        self.assertEqual(hygiene.classify('.git', False, False, True, self.no_read_zero), 'skip')

    def test_hygiene_reject_git_symlink(self):
        self.assertEqual(hygiene.classify('.git', True, False, False, self.no_read_zero), 'error')

    def no_read_zero(self): self.fail('file read')

    def test_hygiene_reject_pycache_and_nul(self):
        self.assertEqual(hygiene.classify('__pycache__', False, True, False, self.no_read_zero), 'error')
        self.assertEqual(hygiene.classify('x', False, False, True, lambda: b'a\0b'), 'error')
        self.assertEqual(hygiene.classify('x', False, False, True, lambda: b'\xff'), 'error')
        self.assertEqual(hygiene.classify('x', True, False, False, self.no_read_zero), 'error')

    def test_fuzz_prefix_agrees(self):
        rng = random.Random(3133)
        for _ in range(200):
            nine = ''.join(str(rng.randrange(10)) for _ in range(9))
            total = cli.payload_sum(nine)
            self.assertEqual(oracle(nine), total)
            digit = (10 - total % 10) % 10
            self.payload((nine + str(digit)).encode(), 'npi ' + nine + str(digit), 0)
            self.payload((nine + str((digit + 1) % 10)).encode(), 'error bad-check')
