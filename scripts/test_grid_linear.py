"""Exercise the published archive, the printed example and two deliberate errors."""
from pathlib import Path
import contextlib
import io
import re
import subprocess
import sys
import types
import unittest
import zipfile

root = Path(__file__).resolve().parents[1]
lesson = (root / 'content/applied-ml/engineer/grid-linear.md').read_text(encoding='utf8')
bundle = root / 'static/practice/grid-linear.zip'
folder = root / 'practice/grid-linear'
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None
    assert sorted(z.namelist()) == sorted(['forecast.py','test_forecast.py','README.md','report.md','figures.py','requirements.txt'])
    for filename in z.namelist():
        assert z.read(filename).decode('utf8').splitlines() == (folder / filename).read_text(encoding='utf8').splitlines()
    code = z.read('forecast.py').decode('utf8')
    tests = z.read('test_forecast.py').decode('utf8')
assert code.strip().splitlines() == re.search(r'```python\n(.*?)\n```',lesson,re.S)[1].strip().splitlines()
result = subprocess.check_output([sys.executable,'-B','-X','utf8','forecast.py'],cwd=folder,encoding='utf8')
assert result.strip()==re.search(r'```text\n(.*?)\n```',lesson,re.S)[1].strip()
for label, source in [('correct', code), ('target leakage',code.replace('model.predict(baseline[:, None])','model.predict(y[first:, None])')),
                      ('training leakage',code.replace('y[:first - 1, None]', 'y[:-1, None]').replace('y[1:first]','y[1:]'))]:
    mod = sys.modules['forecast'] = types.ModuleType('forecast')
    exec(source, mod.__dict__)
    suite = types.ModuleType('lesson_tests')
    exec(tests, suite.__dict__)
    report = unittest.TextTestRunner(stream=io.StringIO()).run(unittest.defaultTestLoader.loadTestsFromModule(suite))
    assert report.testsRun == 5 and not report.errors, report.errors
    if label == 'correct':
        assert report.wasSuccessful(),report.failures
    else:
        assert any('test_no_future_information' in str(t) for t,_ in report.failures)
    print(label, 'OK')
with contextlib.redirect_stdout(io.StringIO()) as out:
    sys.modules['forecast'] = types.ModuleType('forecast')
    exec(code,sys.modules['forecast'].__dict__)
    exec(re.findall(r'```python\n(.*?)\n```',lesson,re.S)[-1],{})
assert all(abs(a-b)<1e-8 for a,b in zip(map(float,out.getvalue().split()),[4.5,4.44736842105263,3.3],strict=True))
print('Exercise 12 OK')
