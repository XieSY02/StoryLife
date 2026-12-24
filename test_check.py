"""Offline checks for the portable handoff."""
import json
from pathlib import Path
import unittest

from check import check

ROOT = Path(__file__).resolve().parent


class ChangesTest(unittest.TestCase):
    def setUp(self):
        self.cast = (ROOT / 'CAST.md').read_text(encoding='utf-8')
        self.example = json.loads((ROOT / 'example.json').read_text(encoding='utf-8'))
        self.patch = self.example[0]

    def test_example(self):
        self.assertEqual(check(self.example, self.cast), [])

    def test_batch_collision(self):
        self.assertTrue(check([self.patch, self.patch], self.cast))

    def test_mismatch(self):
        self.assertTrue(check([dict(self.patch, name='今汐')], self.cast))

    def test_new(self):
        fields = {k: '测试' for k in '可演年龄 外形特征 常见表现 参考图 原作资料 试镜动作'.split()}
        row = dict(self.patch, id='F003', name='测试演员', status='新增', changes=fields)
        sample = '| F001 | 示例甲 | 未设定 | 测试 | 测试 | 待补 |'
        self.assertEqual(check([row], sample), [])
        for bad in (dict(id='F001'), dict(name='示例甲'), dict(changes={'常见表现':'测试'})):
            with self.subTest(bad=bad):
                self.assertTrue(check([dict(row, **bad)], sample))

    def test_pending(self):
        self.assertTrue(check([dict(self.patch, status='待核')], self.cast))
        self.assertFalse(check([dict(self.patch, status='待核', issues=['核实身份'])], self.cast))


if __name__ == '__main__':
    unittest.main()
