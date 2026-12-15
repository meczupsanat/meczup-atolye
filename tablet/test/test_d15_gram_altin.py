"""D15: gram altın TL — PAXG × USD/TRY ÷ 31,1034768 (0 maliyet); BIST 100 araştırma notu."""
import unittest
from datetime import timedelta

import finance_desk as fd
from test_s10_finans import TODAY, fake_fetch


class GramGoldTests(unittest.TestCase):
    def test_formula_and_weekend_uses_previous_business_day_rate(self):
        ounce = {'2026-12-04': 2600.0, '2026-12-05': 2610.0, '2026-12-06': 2620.0, '2026-12-20': 2700.0}
        usdtry = {'2026-12-04': 34.80}  # Cuma; hafta sonu kur yok
        gram = fd.gram_gold(ounce, usdtry)
        self.assertEqual(gram['2026-12-04'], round(2600.0 * 34.80 / 31.1034768, 2))
        self.assertEqual(gram['2026-12-06'], round(2620.0 * 34.80 / 31.1034768, 2))  # Pazar → Cuma kuru
        self.assertNotIn('2026-12-20', gram, 'kur 4 günden eskiyse hesaplanmaz')
        self.assertEqual(fd.gram_gold({}, usdtry), {})

    def test_fetch_all_adds_series_and_it_is_a_forecastable_instrument(self):
        data, errors = fd.fetch_all(fake_fetch(), TODAY)
        self.assertEqual(errors, {})
        self.assertIn('GRAMALTIN', data)
        day = max(d for d in data['USDTRY'])
        self.assertAlmostEqual(data['GRAMALTIN'][day], data['ALTIN'][day] * data['USDTRY'][day] / 31.1034768, places=1)
        self.assertEqual(fd.resolve_instrument('gram altın'), 'GRAMALTIN')
        self.assertEqual(fd.resolve_instrument('altın'), 'ALTIN')
        self.assertEqual(fd.BY_KEY['GRAMALTIN'][2], 'emtia')

    def test_missing_rate_source_says_why(self):
        data, errors = fd.fetch_all(fake_fetch(fail=('ecb',)), TODAY)
        self.assertNotIn('GRAMALTIN', data)
        self.assertEqual(errors['GRAMALTIN'], 'OSError')
        self.assertIn('EVDS', fd.UNAVAILABLE)


if __name__ == '__main__':
    unittest.main()
