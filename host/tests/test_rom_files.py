"""Nome do arquivo, capa e base do usuário (F-22, D326). Os mesmos casos estão em gui/shared/.../RomFilesTest.kt."""
import json
import zlib

import pytest

from oscr_host import database as DB
from oscr_host import romfiles as RF
from oscr_host import userdb as UD
from oscr_host.cli import main

PNG = b"\x89PNG\r\n\x1a\n" + b"p" * 600
JPG = b"\xff\xd8\xff\xe0" + b"j" * 40


@pytest.fixture
def user_db(tmp_path, monkeypatch):
    p = tmp_path / "base" / "my-games.dat"
    monkeypatch.setenv("OSCR_USER_DB", str(p))
    return p


def run(capsys, *argv):
    rc = main(["--json", *map(str, argv)])
    got = capsys.readouterr()
    return rc, json.loads(got.out or got.err)


def names(d):
    return sorted(p.name for p in d.iterdir() if p.is_file())


# ---- nome

@pytest.mark.parametrize("name,want", [
    ("Super Mario World (USA)", "Super Mario World (USA)"), ('A/B: "C"?', "A_B_ _C__"), (" Dr. Mario. ", "Dr. Mario"), ("con", "_con"), ("NUL.x", "_NUL.x"),
    ("ドラゴン", "ドラゴン"), ("a\tb", "a_b")])
def test_file_name(name, want):
    assert RF.file_name(name) == want


@pytest.mark.parametrize("name", ["", "   ", "..", "/", "???"])
def test_file_name_recusa(name):
    with pytest.raises(RF.FileError) as e:
        RF.file_name(name)
    assert e.value.code == "bad_name"


def test_rename_leva_capa_save_e_relatorio(tmp_path):
    for n in ("a.sfc", "a.png", "a.srm", "a.sfc.txt", "ab.srm"):
        (tmp_path / n).write_text(n)
    plan = RF.plan_rename(tmp_path / "a.sfc", "Jogo (USA).sfc")
    assert not plan.shared
    RF.rename(plan)
    assert names(tmp_path) == ["Jogo (USA).png", "Jogo (USA).sfc", "Jogo (USA).sfc.txt", "Jogo (USA).srm", "ab.srm"]
    assert (tmp_path / "Jogo (USA).srm").read_text() == "a.srm"


def test_rename_com_outra_rom_de_mesmo_nome_deixa_capa_e_save(tmp_path):
    for n in ("a.sfc", "a.nes", "a.png"):
        (tmp_path / n).write_text(n)
    plan = RF.plan_rename(tmp_path / "a.sfc", "b")
    RF.rename(plan)
    assert plan.shared and names(tmp_path) == ["a.nes", "a.png", "b.sfc"]


@pytest.mark.parametrize("other", ["b.sfc", "b.srm"])
def test_rename_nunca_grava_por_cima(tmp_path, other):
    for n in ("a.sfc", "a.srm", other):
        (tmp_path / n).write_text(n)
    with pytest.raises(RF.FileError) as e:
        RF.plan_rename(tmp_path / "a.sfc", "b")
    assert e.value.code == "exists" and (tmp_path / other).read_text() == other


def test_rename_desfaz_se_falha_no_meio(tmp_path):
    (tmp_path / "a.sfc").write_text("rom")
    with pytest.raises(OSError):
        RF.rename(RF.RenamePlan(((tmp_path / "a.sfc", tmp_path / "b.sfc"), (tmp_path / "nada.srm", tmp_path / "b.srm"))))
    assert names(tmp_path) == ["a.sfc"]


def test_rename_mesmo_nome(tmp_path):
    (tmp_path / "a.sfc").write_text("x")
    assert RF.plan_rename(tmp_path / "a.sfc", "a").moves == ()


def test_find_game_sem_cabecalho_de_copiadora_e_ordem_do_n64():
    snes = bytearray(0x20000)
    snes[0x7FC0:0x7FE0] = b"JOGO DE TESTE".ljust(21) + bytes([0x20, 2, 7, 3, 1, 0x33, 0]) + bytes.fromhex("0ff0f00f")
    z64 = bytes.fromhex("80371240") + bytes(range(256)) * 16 + b"wxyz"
    db = DB.Database()
    db.add(DB.Entry("S", zlib.crc32(snes), len(snes), "snes.txt"))
    db.add(DB.Entry("N", zlib.crc32(z64), len(z64), "n64.txt"))
    v64 = b"".join(z64[i:i + 2][::-1] for i in range(0, len(z64), 2))
    n64 = b"".join(z64[i:i + 4][::-1] for i in range(0, len(z64), 4))
    for data, ext, want in ((bytes(snes), ".sfc", "S"), (b"\0" * 512 + snes, ".smc", "S"), (z64, ".z64", "N"), (v64, ".v64", "N"), (n64, ".n64", "N")):
        assert RF.find_game(db, data, ext).entry.name == want
    assert RF.find_game(db, b"outro", ".sfc") is None and RF.find_game(None, b"x", ".sfc") is None


# ---- capa

def test_cover_names_do_exato_ao_geral():
    assert RF.cover_names("Donkey Kong Country 2 - Diddy's Kong Quest (USA) (En,Fr) (Rev 1)") == [
        "Donkey Kong Country 2 - Diddy's Kong Quest (USA) (En,Fr) (Rev 1)", "Donkey Kong Country 2 - Diddy's Kong Quest (USA) (En,Fr)",
        "Donkey Kong Country 2 - Diddy's Kong Quest (USA)"]
    assert RF.cover_names("Dig & Spike Volleyball (USA) (Beta)") == ["Dig _ Spike Volleyball (USA) (Beta)", "Dig _ Spike Volleyball (USA)"]
    assert RF.cover_names("X") == ["X"]


def test_cover_repos_e_url():
    gbc = bytes(0x143) + b"\x80" + bytes(100)
    assert RF.cover_repos(b"", ".sfc") == ["Nintendo_-_Super_Nintendo_Entertainment_System"]
    assert RF.cover_repos(b"", ".bin", "sms.txt") == ["Sega_-_Master_System_-_Mark_III"]
    assert RF.cover_repos(gbc, ".gb", "my-games.dat") == ["Nintendo_-_Game_Boy_Color", "Nintendo_-_Game_Boy"]
    assert RF.cover_repos(b"", ".xyz") == []
    assert RF.cover_url("R", "Pokémon (USA, Europe)") == "https://raw.githubusercontent.com/libretro-thumbnails/R/master/Named_Boxarts/Pok%C3%A9mon%20%28USA%2C%20Europe%29.png"


def test_find_cover_segue_o_atalho_e_ignora_o_que_nao_e_png():
    web = {RF.cover_url("R1", "J (USA)"): b"<html>", RF.cover_url("R2", "J (USA)"): b"K (USA).png", RF.cover_url("R2", "K (USA)"): PNG}
    asked = []
    assert RF.find_cover(["R1", "R2"], "J (USA) (Rev 1)", lambda u: asked.append(u) or web.get(u)) == (RF.cover_url("R2", "K (USA)"), PNG)
    assert len(asked) == 5
    assert RF.find_cover(["R1"], "Z", web.get) is None


def test_save_cover_troca_a_de_outra_extensao(tmp_path):
    rom = tmp_path / "a.sfc"
    rom.write_text("rom")
    assert RF.save_cover(rom, JPG).name == "a.jpg"
    assert RF.save_cover(rom, PNG).name == "a.png" and names(tmp_path) == ["a.png", "a.sfc"]
    with pytest.raises(RF.FileError):
        RF.save_cover(rom, b"GIF89a")
    assert (tmp_path / "a.png").read_bytes() == PNG


# ---- base do usuário

def test_user_db_bytes_e_ciclo(tmp_path):
    p = tmp_path / "x" / "my-games.dat"
    assert UD.entries(p) == [] and UD.add(p, 'A & "B" <c>', b"123456789") is False
    assert p.read_bytes() == ('<?xml version="1.0" encoding="UTF-8"?>\n<datafile>\n\t<header><name>oscr_minimal</name></header>\n'
                              '\t<game name="A &amp; &quot;B&quot; &lt;c&gt;"><rom name="A &amp; &quot;B&quot; &lt;c&gt;" size="9" crc="CBF43926"/></game>\n</datafile>\n').encode()
    assert UD.entries(p)[0].name == 'A & "B" <c>'
    assert UD.add(p, "Ação", b"123456789") is True and [e.name for e in UD.entries(p)] == ["Ação"]
    assert UD.remove(p, 1) is None and UD.remove(p, 0xCBF43926) == "Ação" and UD.entries(p) == []


def test_user_db_estragada_nao_e_regravada(tmp_path):
    p = tmp_path / "my-games.dat"
    p.write_text("<datafile><game")
    with pytest.raises(ValueError):
        UD.add(p, "x", b"1")
    assert p.read_text() == "<datafile><game"


# ---- comandos

def test_cli_db_add_identify_rename_remove(tmp_path, capsys, user_db):
    rom = tmp_path / "a.sfc"
    rom.write_bytes(b"minha rom editada")
    rc, r = run(capsys, "rom-rename", "-i", rom)
    assert rc == 1 and rom.exists()
    rc, r = run(capsys, "db-add", "-i", rom, "--name", "Meu Jogo (Tradução)")
    assert rc == 0 and r["replaced"] is False and r["database"] == str(user_db)
    rc, r = run(capsys, "rom-rename", "-i", rom, "--dry-run")
    assert rc == 0 and rom.exists() and r["output"].endswith("Meu Jogo (Tradução).sfc") and r["source"] == "my-games.dat"
    rc, r = run(capsys, "rom-rename", "-i", rom)
    out = tmp_path / "Meu Jogo (Tradução).sfc"
    assert rc == 0 and out.exists() and not rom.exists()
    assert run(capsys, "db-remove", "-i", out)[0] == 0 and run(capsys, "db-remove", "-i", out)[0] == 1


def test_cli_nome_do_usuario_vence_a_base_do_projeto(tmp_path, user_db):
    dat = tmp_path / "outra.dat"
    dat.write_text('<datafile><game name="Oficial"><rom name="Oficial" size="3" crc="%08X"/></game></datafile>' % zlib.crc32(b"abc"))
    UD.add(user_db, "Meu", b"abc")
    assert DB.load_databases([dat], builtin=False, user=user_db).identify(0, b"abc").entry.name == "Meu"
    assert DB.load_databases([dat], builtin=False).identify(0, b"abc").entry.name == "Oficial"


def test_cli_capa(tmp_path, capsys, monkeypatch, user_db):
    rom, img = tmp_path / "a.sfc", tmp_path / "foto.jpg"
    rom.write_bytes(b"rom")
    img.write_bytes(JPG)
    monkeypatch.setattr(RF, "http_get", lambda u: pytest.fail("rede sem o usuário pedir"))
    assert run(capsys, "rom-cover", "-i", rom)[1]["cover"] is None
    assert run(capsys, "rom-cover", "-i", rom, "--image", img)[0] == 0 and (tmp_path / "a.jpg").read_bytes() == JPG
    assert run(capsys, "rom-cover", "-i", rom, "--image", img, "--download")[0] == 64
    assert run(capsys, "rom-cover", "-i", rom, "--download", "--name", "J")[0] == 4
    monkeypatch.setattr(RF, "http_get", {RF.cover_url("Nintendo_-_Super_Nintendo_Entertainment_System", "J (USA)"): PNG}.get)
    rc, r = run(capsys, "rom-cover", "-i", rom, "--download", "--name", "J (USA)", "--yes")
    assert rc == 0 and r["replaced"] and r["url"].endswith("J%20%28USA%29.png") and names(tmp_path) == ["a.png", "a.sfc", "foto.jpg"]
    assert run(capsys, "rom-cover", "-i", rom, "--download", "--name", "K", "--yes")[0] == 1

    def cai(_):
        raise OSError("sem rede")
    monkeypatch.setattr(RF, "http_get", cai)
    assert run(capsys, "rom-cover", "-i", rom, "--download", "--name", "K", "--yes")[0] == 1 and (tmp_path / "a.png").read_bytes() == PNG
