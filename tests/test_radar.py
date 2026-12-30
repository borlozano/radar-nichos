import copy
import datetime as dt
import unittest

from radar import puntuar as p, recoger_local as r
from radar.comun import leer, lista_nichos, ruta
from radar.generar_web import generar

AHORA = dt.datetime(2027, 1, 4, tzinfo=dt.timezone.utc)
PESOS = {"demanda": 25, "oportunidad": 20, "ingresos": 20, "hueco": 15, "tendencia": 10, "facilidad": 10}
NICHO = {"id": "roma", "nombre": "Roma", "tema": "Historia", "es": "imperio romano", "en": "roman empire", "facilidad_ia": 3, "ingresos": 3}


def video(i, idioma="es", visitas=5000, subs=1000, tipo="video", dias=10, **extra):
    base = {"id": "%s%09d" % (idioma, i), "title": "Roma %d" % i, "viewCount": visitas, "type": tipo,
            "date": (AHORA - dt.timedelta(days=dias)).isoformat(), "input": NICHO[idioma],
            "numberOfSubscribers": subs, "channelName": "Canal %d" % i, "hashtags": []}
    return dict(base, **extra)


def nota(bruto, historico=()):
    v, _ = p.limpiar(bruto, [NICHO], AHORA, 45)
    return p.puntuar(v, [NICHO], PESOS, list(historico))[0]


class Pruebas(unittest.TestCase):
    def test_recategorizar(self):
        base = {"titulo": "La vida en Roma", "idioma": "es", "nicho": "roma"}
        v = [dict(base, id=i) for i in "abcde"] + [dict(base, id="a", idioma="en")]
        r, c = p.recategorizar(v, {"a": "roma", "b": "espacio", "c": "fuera", "d": "dudoso"})
        self.assertEqual({x["id"]: x["nicho"] for x in r}, {"a": "roma", "b": "espacio"})
        self.assertEqual(len(r), 2)
        self.assertEqual(c, {"confirmados": 1, "movidos": 1, "fuera": 1, "dudoso": 1, "sin clasificar": 1})

    def test_solo_ia_en_los_ejemplos(self):
        base = {"formato": "largo", "visitas": 90000, "subs": 900, "dias": 3, "idioma": "es", "titulo": "t", "nicho": "x"}
        vs = [dict(base, id=i, canal=i) for i in ("nasa", "ia", "dibujo", "sinmirar")] + [dict(base, id="dice", canal="dice", sin_ia=True)]
        p.marcar_ia(vs, {"ia": "si", "dice": "si", "dibujo": "posible"}, {"nasa": "imagen-real"})
        self.assertEqual([v["aspecto_ia"] for v in vs], ["no", "si", "posible", None, "no"])
        self.assertEqual({v["id"] for l in p.tops(vs)["largo"].values() for v in l}, {"ia"})
        self.assertTrue(p.DICE_SIN_IA.search("EVERY BATTLE | NOT AI") and p.DICE_SIN_IA.search("[SIN IA] 5 casos"))

    def test_suscriptores_cortados(self):
        self.assertIsNone(p.subs_fiables({"numberOfSubscribers": 456, "viewCount": 775000}))
        self.assertEqual(p.subs_fiables({"numberOfSubscribers": 157, "viewCount": 157000, "firmas": 1}), 157)
        self.assertEqual(p.subs_fiables({"numberOfSubscribers": 5000, "viewCount": 9000}), 5000)
        d = {"id": "x", "creators": ["A", "B"], "channel_follower_count": 456}
        self.assertIsNone(r.ficha(d, "b")["numberOfSubscribers"])

    def test_idioma_real(self):
        self.assertEqual(p.idioma_real({"titulo": "How the war was lost", "idioma": "es"}), "en")
        self.assertEqual(p.idioma_real({"titulo": "Roma", "idioma": "es"}), "es")
        self.assertEqual(p.idioma_real({"titulo": "La guerra", "idioma": "es", "audio": "en-US"}), "en")

    def test_un_viral_no_dispara_la_nota(self):
        normal = [video(i, l) for l in ("es", "en") for i in range(9)]
        viral = copy.deepcopy(normal)
        viral[0]["viewCount"] = 90000000
        self.assertLess(abs(nota(viral)["total"] - nota(normal)["total"]), 5)

    def test_sin_suscriptores(self):
        r = nota([video(i, l, subs=None) for l in ("es", "en") for i in range(9)])
        self.assertIsNone(r["notas"]["oportunidad"])
        self.assertIsNotNone(r["total"])

    def test_pocos_videos_no_puntua(self):
        r = nota([video(1), video(2)])
        self.assertIsNone(r["total"])
        self.assertEqual(r["confianza"], "baja")

    def test_tendencia_necesita_cuatro_semanas(self):
        bruto = [video(i, l) for l in ("es", "en") for i in range(9)]
        semana = {"demanda": {"roma": {"largo": 10}}}
        self.assertIsNone(nota(bruto, [semana] * 2)["notas"]["tendencia"])
        self.assertGreater(nota(bruto, [semana] * 3)["notas"]["tendencia"], 50)

    def test_hueco_baja_si_hay_oferta_fuerte_en_espanol(self):
        en = [video(i, "en", 100000) for i in range(9)]
        libre = nota(en + [video(i, "es", 2000) for i in range(9)])
        lleno = nota(en + [video(i, "es", 900000) for i in range(9)])
        self.assertGreater(libre["notas"]["hueco"], lleno["notas"]["hueco"])

    def test_limpieza(self):
        bruto = [video(1), video(1), video(2, dias=200), video(3, date=None), video(4, tipo="stream"),
                 video(5, title="How the empire was lost and what is left of it"), video(6, tipo="shorts")]
        v, d = p.limpiar(bruto, [NICHO], AHORA, 45)
        self.assertEqual([x["formato"] for x in v], ["largo", "short"])
        self.assertEqual(d["otro idioma"], 1)

    def test_portugues_no_cuenta_como_espanol(self):
        for t in ("Veja o Quanto o Universo É Imenso (Dimensões Aterrorizantes)", "IMPÉRIO ROMANO — A História Completa",
                  "O que você não sabe sobre Roma"):
            self.assertTrue(p.idioma_distinto(t, "es"), t)
        for t in ("La Historia Completa del Imperio Romano", "Imperio bizantino: la última Roma que sobrevivió mil años",
                  "Lo más frío del universo no está en el espacio", "Julio César rodeó una ciudad", "Los dos Césares",
                  "Barça: historia de los colores", "¿Quién rompió las murallas de Constantinopla?"):
            self.assertFalse(p.idioma_distinto(t, "es"), t)

    def test_pistas_de_ia(self):
        si = ["Roma creada con inteligencia artificial", "Rome #aivideo", "made with AI"]
        no = ["La historia de Maia", "Said the emperor"]
        for texto in si + no:
            v, _ = p.limpiar([video(1, text=texto)], [NICHO], AHORA, 45)
            self.assertEqual(v[0]["ia"], texto in si, texto)

    def test_descubre_y_rota(self):
        bruto = [video(i, title="Vikingos feroces %d" % i) for i in range(4)]
        v, _ = p.limpiar(bruto, [NICHO], AHORA, 45)
        c = p.candidatos(v, [NICHO], {}, 1)
        self.assertEqual(c[0]["termino"], "vikingos feroces")
        self.assertEqual(p.candidatos(v, [NICHO], {"exp-vikingos-feroces": 0}, 1), [])
        activos = [{"id": "exp-x", "termino": "x", "idioma": "es", "semanas": 0}]
        res = [{"id": "roma", "total": 60, "exploracion": False}, {"id": "exp-x", "total": 10, "exploracion": True}]
        self.assertEqual(p.rotar(activos, res, c, {}, 1)["salen"], ["x"])
        self.assertEqual(p.rotar(activos, res, [], {}, 1)["salen"], [])

    def test_titulos_ajenos_no_cuelan_codigo(self):
        self.assertNotIn("</script>", generar({"t": "</script><b>"}, {}, "__DATOS__"))

    def test_demanda_separa_tema_y_ia(self):
        ia = [{"por_dia": 100}] * 5
        mezcla, propia = p.mezclar_demanda(90, ia, "largo")
        self.assertLess(propia, 50)
        self.assertAlmostEqual(mezcla, 0.35 * 90 + 0.65 * propia)
        self.assertEqual(p.mezclar_demanda(90, ia[:4], "largo"), (90, None))
        self.assertEqual(p.mezclar_demanda(90, ia, "short"), (90, None))

    def test_busqueda_retirada_no_se_tira(self):
        v = [dict(video(1), input="urban legends", idioma_audio="en-US")]
        extra = p.busquedas_retiradas(v, [NICHO])
        self.assertEqual(extra, [{"id": "retirada", "en": "urban legends"}])
        self.assertEqual(p.busquedas_retiradas([video(1)], [NICHO]), [])

    def test_hora_limite(self):
        import datetime as dt
        from radar.recoger_local import pasada_la_hora
        self.assertFalse(pasada_la_hora(None))
        self.assertFalse(pasada_la_hora("2026-12-30T05:28", dt.datetime(2026, 12, 30, 5, 27)))
        self.assertTrue(pasada_la_hora("2026-12-30T05:28", dt.datetime(2026, 12, 30, 5, 28)))

    def test_configuracion(self):
        c = leer(ruta("config", "nichos.json"))
        self.assertEqual(sum(c["pesos"].values()), 100)
        self.assertEqual(len(c["nichos"]), len({n["id"] for n in c["nichos"]}))
        n = lista_nichos(c, {})
        self.assertEqual(len(n), len(c["nichos"]) + 4)
        self.assertTrue(all(x["etiqueta_es"] and x["etiqueta_en"] and 1 <= x["ingresos"] <= 5 for x in c["nichos"]))

    def test_portugues_con_titulo_traducido(self):
        v, d = p.limpiar([video(1, title="Historia completa de Roma", hashtags=["história", "império romano"])], [NICHO], AHORA, 45)
        self.assertEqual((v, d), ([], {"otro idioma": 1}))

    def test_otros_idiomas(self):
        for t in ("لا تلمس علامة ميكي ماوس", "Tại Sao Bạn Không Thể Tự Cù", "Sie wollte wegrennen, aber die Polizei war schneller!",
                  "Sirf Ek Bahana Aur 93% Log Ho Gaye Taiyar"):
            self.assertTrue(p.otro_idioma(t), t)
        for t in ("They Entered a Forbidden Zone in The Amazon", "How to Die in Rome", "Las estrellas más peligrosas del Universo",
                  "¿Qué pasaría si tuvieras los ojos en las rodillas? 👀🦵", "He Was a War Hero", "En Roma las mujeres ya usaban sujetador",
                  "The Die Is Cast: War in Rome", "La mujer que desapareció sin dejar rastro 😱"):
            self.assertFalse(p.otro_idioma(t), t)

    def test_visitas_minimas(self):
        v, d = p.limpiar([video(1, visitas=20), video(2, visitas=900)], [NICHO], AHORA, 45, 500)
        self.assertEqual(len(v), 1)

    def test_reparto_equilibrado_y_parada(self):
        listas = {("a", "largo"): ["1", "2"], ("b", "largo"): ["3"], ("a", "short"): ["4"]}
        self.assertEqual([x[0] for x in r.turnos(listas, {"largo": 2, "short": 1})], ["1", "3", "4", "2"])
        self.assertTrue(r.bloqueado("ERROR: Sign in to confirm you’re not a bot"))
        self.assertTrue(r.bloqueado("HTTP Error 429: Too Many Requests"))
        self.assertFalse(r.bloqueado("ERROR: Private video"))


if __name__ == "__main__":
    unittest.main()
