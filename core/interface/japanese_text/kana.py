"""Labels for MH4U's embedded Japanese key sets. Only the pane names and styles come from the game."""

import unicodedata

from core.game.files.gui.lyt import name_hash
from core.game.files.text.skmt import Message

# Five rows, right to left on the kana page. A space has no key. The phone cycles down each column.
ROWS = ("あいうえお", "かきくけこ", "さしすせそ", "たちつてと", "なにぬねの", "はひふへほ",
        "まみむめも", "や ゆ よ", "らりるれろ", "わ を ん")
SMALL = dict(zip("あいうえおつやゆよわ", "ぁぃぅぇぉっゃゅょゎ", strict=True))
KATA = str.maketrans({code: code + 0x60 for code in range(ord("ぁ"), ord("ん") + 1)})
SIGNS = ("、。！？・ー「」『』【】々…※〒〜￥☆★♪○●△▲□■◇◆←↑→↓",
         ".,?!:;'\"`~^_-/\\|()[]{}<>@#$%&*+=",
         "×÷≠≦≧∞±℃√⇒⇔¥£€§¶©®™°♭•†‡♀♂")


def _marked(keys: str, mark: str) -> str:
    """Only voiced and semi-voiced pairs with a single glyph in the font."""
    out = []
    for key in keys:
        pair = unicodedata.normalize("NFC", key + mark)
        out.append(pair if len(pair) == 1 and pair not in "ゔヷヸヹヺ" else " ")
    return "".join(out)


def messages(romaji: str) -> dict[str, Message]:
    """Build the key tables in the order of the controls in Keytop_50on, Keytop_qwerty and Keytop_cellphone."""
    def label(text: str, pane: str) -> Message:
        return Message(text, name_hash("Keytop_" + pane))

    shift = "!\"#$%&'()*_" + "QWERTYUIOPASDFGHJKL;『』ZXCVBNM！？+~@"
    result = {
        "qwerty_keytop_jp": Message(romaji), "qwerty_keytop_jp_c": Message(romaji.upper()),
        "qwerty_keytop_jp_s": Message(shift),
        "qwerty_eiji": label("ABC", "qwerty_T_romanKey_00"),
        "qwerty_hiragana": label("かな", "qwerty_T_romanKey_01"),
        "qwerty_katakana": label("カナ", "qwerty_T_romanKey_02"),
        "qwerty_conv": label("変換", "qwerty_T_key_Spc"),
        "cell_l01": label("あいう", "cellphone_T_key_L01"), "cell_l02": label("アイウ", "cellphone_T_key_L02"),
        "cell_caps": Message("ABC"), "cell_conv": label("変換", "cellphone_T_key_Tra"),
        "cell_space": label("空白", "cellphone_T_key_Spc"), "grid_conv": label("変換", "grid_T_key_Tra"),
    }
    for key, pane, text in (("hiragana", "hira", "かな"), ("katakana", "kata", "カナ"),
                            ("dakuten", "dakuten", "゛"), ("handakuten", "handakuten", "゜"),
                            ("sutegana", "sutegana", "小字"), ("bar", "bar", "ー"),
                            ("space", "Spc", "空白"), ("conv", "Spc", "変換")):
        result["kana50_" + key] = label(text, "50on_T_key_" + pane)

    grid = "".join(row[i] for i in range(5) for row in reversed(ROWS))
    cycles = [row.replace(" ", "") + "".join(SMALL.get(c, "") for c in row) for row in ROWS]
    cycles.insert(9, "")
    cycles[10] += "ー"
    cycles.append("、。？！・")
    tops = [row[:1] for row in cycles[:10]] + ["わをんー", "、。？！"]
    for suffix, script in (("h", "hira"), ("k", "kata")):
        keys = grid if suffix == "h" else grid.translate(KATA)
        small = "".join(SMALL.get(key, " ") for key in grid)
        name = "kana50_keytop_" + suffix
        result[name] = Message(keys)
        result[name + "_daku"] = Message(_marked(keys, "\u3099"))
        result[name + "_handaku"] = Message(_marked(keys, "\u309a"))
        result[name + "_sute"] = Message(small if suffix == "h" else small.translate(KATA))
        for kind, groups in (("keytop", tops), ("input", cycles)):
            text = "\n".join(groups)
            result[f"cell_{kind}_{script}"] = Message(text if suffix == "h" else text.translate(KATA))

    # _texts replaces the first eleven rows with the local letter groups, keeping the extra key.
    for suffix in ("", "_c"):
        result["cell_keytop_jp" + suffix] = Message("\n" * 11 + "、。？！")
        result["cell_input_jp" + suffix] = Message("~_" + "\n" * 11 + "、。？！・")
    for index, signs in enumerate(SIGNS):
        result[f"sign_keytop_jp_0{index}"] = Message(signs)
    return result
