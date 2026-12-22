import unittest

from adaptive_router import classify, select


class RouterTest(unittest.TestCase):
    def setUp(self):
        self.inventory=[{"gpu":1,"models":[{"name":x} for x in
                         ("qwen3:8b","qwen2.5-coder:7b","deepseek-r1:8b","bge-m3:567m")]},
                        {"gpu":2,"models":[{"name":"qwen3.5:4b"}]},
                        {"gpu":3,"models":[{"name":"qwen3.5:4b"}]}]
        self.devices=[{"index":0,"utilization_pct":0},{"index":1,"utilization_pct":85},{"index":2,"utilization_pct":5}]

    def choose(self,prompt,kind="auto",gpus=(1,2,3),objective="balanced"):
        return select(prompt,kind,self.inventory,self.devices,gpus,objective)

    def test_turkish_task_types(self):
        for prompt,kind in [("Selam, nasılsın?","chat"),("Python kodu yaz","code"),
                            ("12 volt 6 ohm direnç","engineering"),
                            ("Bu metni Almancaya çevir","translation"),
                            ("İki yöntemi karşılaştır","reasoning"),
                            ("Kamera optik tasarımı","vision"),("Birim test yaz","test")]:
            with self.subTest(prompt=prompt):
                self.assertEqual(classify(prompt),kind)

    def test_specialties(self):
        self.assertEqual(self.choose("Merhaba")["selected"]["model"],"qwen3:8b")
        self.assertEqual(self.choose("Python kodu")["selected"]["model"],"qwen2.5-coder:7b")
        self.assertEqual(self.choose("Karşılaştır")["selected"]["model"],"deepseek-r1:8b")

    def test_explicit_kind(self):
        self.assertEqual(classify("hello","engineering"),"engineering")
        self.assertEqual(classify("hello","analysis"),"reasoning")

    def test_live_inventory_and_load(self):
        result=self.choose("Merhaba",gpus=(2,3))
        self.assertEqual(result["selected"]["gpu"],3)
        self.assertEqual(result["selected"]["model"],"qwen3.5:4b")

    def test_small_model_policy(self):
        self.assertEqual(self.choose("Merhaba",objective="speed")["selected"]["gpu"],3)

    def test_no_ineligible_model(self):
        result=select("hello","auto",[{"gpu":1,"models":[{"name":"bge-m3:567m"}]}],[],[1])
        self.assertEqual(result["status"],"UNAVAILABLE")
        self.assertIsNone(result["selected"])

    def test_no_fake_telemetry(self):
        result=select("hello","auto",self.inventory,[],[1])
        self.assertIsNone(result["selected"]["gpu_load_pct"])
        self.assertEqual(result["quality"],"UNVERIFIED_DRAFT")

    def test_invalid_policy(self):
        with self.assertRaises(ValueError):
            self.choose("hello",objective="invalid")

    def test_receipt_has_no_prompt(self):
        self.assertNotIn("unique-secret-text",str(self.choose("unique-secret-text")))


if __name__=="__main__":
    unittest.main()
