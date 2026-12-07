"""회로도 전체 생성: python3 tools/build.py
주의: .kicad_sch를 다시 만듭니다. KiCad에서 손으로 고친 시트는 여기서 지우고 쓰세요."""
import lib  # noqa: F401  (platform.kicad_sym 생성)
from ksch import save_root
import power, mcu, codec, jacks, ui
save_root([power.draw(), mcu.draw(), codec.draw(), jacks.draw(), ui.draw()])
