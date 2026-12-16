"""Titles with characters that Suno/Toolkit and safe() sanitize differently must still match."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import export_helpers as e

def test():
    k=e.file_key
    assert k('Crossroads at 4:04 (Version 1)')==k('Crossroads at 4 04 (Version 1)')==k('Crossroads at 4_04 (Version 1)')
    assert k('AC/DC Tribute')==k('AC DC Tribute')
    assert k('Pins in the Doll (Version 1)')!=k('Pins in the Doll (Version 2)')
    assert k('Gris-Gris')=='gris-gris'
    print('filename key tests passed')
if __name__=='__main__':test()
