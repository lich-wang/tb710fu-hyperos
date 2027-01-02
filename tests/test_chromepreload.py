"""Offline regression tests for the audited HyperOS platform preinstall hooks."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from tb import chromepreload
from tb.sources import SourceError


SOURCE = '''.class public Lcom/android/server/pm/MiuiPlatformPreinstallConfig;
.super Lcom/android/server/pm/MiuiPreinstallConfig;

.method protected getLegacyPreinstallList(ZZ)Ljava/util/List;
    .locals 1
    .param p1, "isFirstBoot"    # Z
    .annotation system Ldalvik/annotation/Signature;
        value = {"(ZZ)", "Ljava/util/List<", "Ljava/lang/String;", ">;"}
    .end annotation
    .line 42
    new-instance v0, Ljava/util/ArrayList;
    invoke-direct {v0}, Ljava/util/ArrayList;-><init>()V
    .local v0, "legacyPreinstallList":Ljava/util/List;
    return-object v0
.end method

.method protected needLegacyPreinstall(Ljava/lang/String;Ljava/lang/String;)Z
    .locals 1
    .param p1, "apkPath"    # Ljava/lang/String;
    .param p2, "pkgName"    # Ljava/lang/String;
    .line 74
    const/4 v0, 0x0
    return v0
.end method

.method protected needIgnore(Ljava/lang/String;Ljava/lang/String;)Z
    .locals 1
    const/4 v0, 0x0
    return v0
.end method
'''


class PreinstallTests(unittest.TestCase):
    def test_exact_chrome_directory_registered_for_both_hooks(self):
        for directory in ('data-app/Chrome', 'data-app/split-Chrome'):
            with self.subTest(directory=directory):
                result = chromepreload.patch(SOURCE, directory)
                self.assertEqual(result.count('"/product/' + directory + '"'), 1)
                self.assertEqual(result.count('->' + chromepreload.MARK + '()'), 2)
                self.assertIn('List;->add(Ljava/lang/Object;)Z', result)
                self.assertIn('"com.android.chrome"', result)
                self.assertIn('String;->equals(Ljava/lang/Object;)Z', result)
                self.assertEqual(result[result.index('.method protected needIgnore'):].split('.end method')[0],
                                 SOURCE[SOURCE.index('.method protected needIgnore'):].split('.end method')[0])

    def test_reject_unreviewed_directory(self):
        for directory in ('data-app', '../data/app', 'data-app/split-Other', 'data-app/Chrome/child'):
            with self.subTest(directory=directory), self.assertRaises(SourceError):
                chromepreload.patch(SOURCE, directory)

    def test_reject_changed_existing_platform_rules(self):
        for changed in (SOURCE.replace('const/4 v0, 0x0', 'const/4 v0, 0x1', 1),
                        SOURCE.replace('    return-object v0', '    invoke-static {}, LOther;->run()V\n    return-object v0'),
                        SOURCE.replace('.locals 1', '.locals 2', 1)):
            with self.subTest(changed=changed), self.assertRaises(SourceError):
                chromepreload.patch(changed, 'data-app/split-Chrome')

    def test_reject_missing_duplicate_or_already_patched_hooks(self):
        for changed in ('', SOURCE + SOURCE, chromepreload.patch(SOURCE, 'data-app/split-Chrome')):
            with self.subTest(changed=changed), self.assertRaises(SourceError):
                chromepreload.patch(changed, 'data-app/split-Chrome')


if __name__ == '__main__':
    unittest.main()
