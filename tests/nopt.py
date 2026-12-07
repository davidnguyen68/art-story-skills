# Run a script as if psd-tools were not installed (as in the ChatGPT sandbox).
import sys, runpy
sys.modules['psd_tools'] = None
script = sys.argv[1]; sys.argv = sys.argv[1:]
runpy.run_path(script, run_name='__main__')
