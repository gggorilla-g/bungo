# wood40.py — wood3d.py を40個で動かすだけ（書き出しの台から scr=wood40 で呼ぶため）
import os, sys, runpy
os.environ["NBALL"] = "40"; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); runpy.run_path(os.path.join(sys.path[0], "wood3d.py"), run_name="__main__")
