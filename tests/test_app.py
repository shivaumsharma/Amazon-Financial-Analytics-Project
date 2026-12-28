import os
import subprocess
import sys

import pytest
from streamlit.testing.v1 import AppTest

PAGES = ["annual_overview", "quarterly_analysis", "customer_analytics"]


def open_page(root, name):
    return AppTest.from_file(str(root / "Python" / "views" / f"{name}.py"), default_timeout=60).run()


@pytest.mark.parametrize("name", PAGES)
def test_page_runs_without_errors(root, name):
    app = open_page(root, name)
    assert not app.exception and not app.error
    assert app.title[0].value


def test_router_opens_the_annual_page(root):
    app = AppTest.from_file(str(root / "Python" / "app.py"), default_timeout=60).run()
    assert not app.exception
    assert "Amazon" in app.title[0].value


def test_annual_year_filter_still_works(root):
    app = open_page(root, "annual_overview")
    before = app.metric[0].value
    app.multiselect[0].set_value([2020, 2021, 2022]).run()
    assert not app.exception
    assert app.metric[0].value != before
    app.multiselect[0].set_value([]).run()
    assert not app.exception


def test_quarterly_metric_switch(root):
    app = open_page(root, "quarterly_analysis")
    app.radio[0].set_value("Net margin").run()
    assert not app.exception


def test_sample_size_slider(root):
    app = open_page(root, "customer_analytics")
    assert "Not big enough" in app.warning[0].value
    app.slider[0].set_value(80).run()
    assert not app.exception
    assert any("Big enough" in message.value for message in app.success)


def test_new_pages_do_not_load_slow_packages(root):
    code = """
import sys
from streamlit.testing.v1 import AppTest
for page in ("quarterly_analysis", "customer_analytics"):
    assert not AppTest.from_file(f"Python/views/{page}.py", default_timeout=60).run().exception
print([name for name in ("statsmodels", "scipy", "sklearn") if name in sys.modules])
"""
    env = {**os.environ, "PYTHONPATH": "Python"}
    done = subprocess.run([sys.executable, "-c", code], cwd=root, env=env, capture_output=True, text=True)
    assert done.stdout.strip().endswith("[]"), done.stdout + done.stderr
