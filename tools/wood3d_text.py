# wood3d_text.py — wood3d に重ねる文字（原本と同じ題。明るい背景なので焦げ茶）。python3 tools/wood3d_text.py out.png
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import trendkit as T
p = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(p, "RGBA"); INK, SUB = (74, 48, 30, 255), (150, 104, 52, 255)
T.fit_text(d, (540, 118), "カノン進行を", 54, 980, SUB); T.fit_text(d, (540, 190), "落ちるボールで鳴らすと？", 60, 980, INK); T.fit_text(d, (540, 1610), "18秒後に全部そろう", 56, 980, INK)
import enaccent as EA; f = EA.FB(24); s = "TEN BALLS IN CANON"; EA._trk(d, 1080, 1682, s, f, [(158, 138, 112, 255)] * len(s), 7)
p.save(sys.argv[1])
