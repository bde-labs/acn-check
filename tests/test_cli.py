import os
import stat
import subprocess
import sys
import unittest
from unittest import mock

from acn_check import cli


USAGE = b'usage: acn-check FILE\n'
HELP = USAGE + b'Check one saved nine-digit company number.\n'
VALID = '''000000019 000250000 000500005 000750005 001000004 001250004
001500009 001749999 001999999 002249998 002499998 002749993 002999993
003249992 003499992 003749988 003999988 004249987 004499987 004749982
004999982 005249981 005499981 005749986 005999977 006249976 006499976
006749980 006999980 007249989 007499989 007749975 007999975 008249974
008499974 008749979 008999979 009249969 009499969 009749964 009999964
010249966 010499966 010749961 004085616'''.split()


class CliTests(unittest.TestCase):
    def run_cli(self, args, data=b'', mode=stat.S_IFREG, lstat_error=None, open_error=None, read_error=None):
        stdout, stderr = mock.Mock(), mock.Mock()
        info = mock.Mock(st_mode=mode)
        with mock.patch.object(sys, 'argv', ['acn-check'] + args), \
             mock.patch.object(sys, 'stdout', stdout), mock.patch.object(sys, 'stderr', stderr), \
             mock.patch.object(cli.os, 'lstat', return_value=info, side_effect=lstat_error), \
             mock.patch.object(cli.os, 'open', return_value=42, side_effect=open_error) as opened, \
             mock.patch.object(cli.os, 'read', return_value=data, side_effect=read_error) as read, \
             mock.patch.object(cli.os, 'close'):
            code = cli.main()
        out = ''.join(call.args[0] for call in stdout.write.call_args_list).encode()
        err = ''.join(call.args[0] for call in stderr.write.call_args_list).encode()
        return (code, out, err), opened, read

    def expect(self, data, code, output):
        result, _, read = self.run_cli(['input'], data)
        self.assertEqual(result, (code, output, b''))
        read.assert_called_once_with(42, 65)

    def test_zero_arguments_usage(self): self.assertEqual(self.run_cli([])[0], (2, b'', USAGE))
    def test_two_arguments_usage(self): self.assertEqual(self.run_cli(['a', 'b'])[0], (2, b'', USAGE))
    def test_unknown_option_usage(self): self.assertEqual(self.run_cli(['-x'])[0], (2, b'', USAGE))
    def test_help_with_file_usage(self): self.assertEqual(self.run_cli(['--help', 'x'])[0], (2, b'', USAGE))
    def test_double_dash_usage(self): self.assertEqual(self.run_cli(['--'])[0], (2, b'', USAGE))
    def test_newline_option_usage(self): self.assertEqual(self.run_cli(['-x\ny'])[0], (2, b'', USAGE))
    def test_help_short(self): self.assertEqual(self.run_cli(['-h'])[0], (0, HELP, b''))
    def test_help_long(self): self.assertEqual(self.run_cli(['--help'])[0], (0, HELP, b''))

    def columns(self, width):
        result = subprocess.run([sys.executable, '-B', '-m', 'acn_check', '--help'], env={'COLUMNS': width}, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, HELP, b''))
    def test_help_columns_40(self): self.columns('40')
    def test_help_columns_80(self): self.columns('80')
    def test_filename_dash_is_opened(self):
        result, opened, _ = self.run_cli(['-'], b'004085616')
        self.assertEqual(result, (0, b'acn 004085616\n', b''))
        opened.assert_called_once_with('-', os.O_RDONLY)
    def test_missing_path_unreadable(self): self.assertEqual(self.run_cli(['missing'], lstat_error=OSError())[0], (1, b'error unreadable\n', b''))
    def test_newline_path_unreadable(self): self.assertEqual(self.run_cli(['missing\nfile'], lstat_error=OSError())[0], (1, b'error unreadable\n', b''))
    def test_directory_unreadable(self): self.assertEqual(self.run_cli(['dir'], mode=stat.S_IFDIR, read_error=OSError())[0], (1, b'error unreadable\n', b''))
    def test_permission_unreadable(self): self.assertEqual(self.run_cli(['file'], open_error=PermissionError())[0], (1, b'error unreadable\n', b''))
    def test_symlink_not_opened(self):
        result, opened, _ = self.run_cli(['link'], mode=stat.S_IFLNK)
        self.assertEqual(result, (1, b'error symlink\n', b''))
        opened.assert_not_called()

    def test_published_same_stdout(self):
        self.assertEqual(self.run_cli(['x'], b'004085616')[0], self.run_cli(['x'], b'004 085 616')[0])
    def test_page_valid_list(self):
        for number in VALID:
            with self.subTest(number=number):
                self.expect(number.encode(), 0, ('acn ' + number + '\n').encode())
                changed = number[:-1] + str((ord(number[-1]) - 48 + 1) % 10)
                self.expect(changed.encode(), 1, b'error bad-check\n')
    def module(self, name, path, code, output):
        result = subprocess.run([sys.executable, '-B', '-m', name, path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (code, output, b''))
    def test_module_acn_check(self): self.module('acn_check', 'samples/clean.acn', 0, b'acn 004085616\n')
    def test_module_acn_check_cli(self): self.module('acn_check.cli', 'samples/clean.acn', 0, b'acn 004085616\n')
    def test_sample_clean_stdout(self): self.module('acn_check', 'samples/clean.acn', 0, b'acn 004085616\n')
    def test_sample_fail_stdout(self): self.module('acn_check', 'samples/bad-check.acn', 1, b'error bad-check\n')
    def test_pass_stderr_empty(self): self.assertEqual(self.run_cli(['x'], b'004085616')[0], (0, b'acn 004085616\n', b''))
    def test_bad_check_does_not_echo_digits(self): self.assertEqual(self.run_cli(['x'], b'004085617')[0], (1, b'error bad-check\n', b''))


def add_case(name, data, code, output):
    def test(self):
        self.expect(data, code, output)
    setattr(CliTests, 'test_' + name, test)


for name, data in {
    'too_large_65': b'A' * 65,
    'sixty_four_digits_plus_lf_too_large': b'1' * 64 + b'\n',
}.items():
    add_case(name, data, 1, b'error too-large\n')
for name, data in {
    'sixty_four_letters_bad_char': b'A' * 64, 'hyphen_bad_char': b'004-085-616',
    'letter_bad_char': b'00408561A', 'unicode_digit_bad_char': '００４085616'.encode(),
    'tab_bad_char': b'004\t085616', 'cr_bad_char': b'004085616\r',
    'crlf_bad_char': b'004085616\r\n', 'internal_lf_bad_char': b'004\n085616',
    'trailing_space_bad_char': b'004085616 ', 'leading_space_bad_char': b' 004085616',
    'double_space_bad_char': b'004  085 616', 'single_space_bad_char': b' ',
    'uneven_groups_bad_char': b'00 4085 616', 'four_groups_bad_char': b'004 085 616 000',
    'spaces_only_bad_char': b'   ', 'plus_bad_char': b'+004085616',
    'wrong_space_shape_not_stripped': b'0 04085616',
}.items():
    add_case(name, data, 1, b'error bad-char\n')
for name, data in {'empty_bad_length': b'', 'lone_lf_bad_length': b'\n',
                   'eight_digits_bad_length': b'00408561', 'ten_digits_bad_length': b'0040856160',
                   'sixty_four_digits_bad_length': b'1' * 64}.items():
    add_case(name, data, 1, b'error bad-length\n')
for name, data, digits in [
    ('published_compact_pass', b'004085616', b'004085616'),
    ('published_spaced_pass', b'004 085 616', b'004085616'),
    ('complement_ten_compact_pass', b'000250000', b'000250000'),
    ('complement_ten_spaced_pass', b'000 250 000', b'000250000'),
    ('all_zero_pass', b'000000000', b'000000000'), ('max_sum_pass', b'999999996', b'999999996'),
]:
    add_case(name, data, 0, b'acn ' + digits + b'\n')
for name, data in {'published_off_by_one': b'004085617', 'published_spaced_off_by_one': b'004 085 617',
                   'complement_ten_neighbor_bad_check': b'000250001', 'all_zero_neighbor_bad_check': b'000000001',
                   'max_sum_neighbor_bad_check': b'999999997'}.items():
    add_case(name, data, 1, b'error bad-check\n')
for weight, number in [(8, '100000002'), (7, '010000003'), (6, '001000004'), (5, '000100005'),
                       (4, '000010006'), (3, '000001007'), (2, '000000108'), (1, '000000019')]:
    add_case('weight_' + str(weight), number.encode(), 0, ('acn ' + number + '\n').encode())
