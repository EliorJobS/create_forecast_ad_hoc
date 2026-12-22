import subprocess
import sys


def test_python_m_help():
    result = subprocess.run(
        [sys.executable, "-m", "jtmt_forecast", "--help"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "jtmt-forecast" in result.stdout
