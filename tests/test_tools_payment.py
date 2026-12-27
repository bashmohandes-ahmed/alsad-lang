import os, tempfile, unittest
from alsad import format_source, lint_source, SadDebugger
from alsad.payment import paypal_checkout_link, paypal_me_link, stripe_payment_link, verify_webhook_hmac
from alsad.tools import add_dependency, init_package, install_dependencies
from alsad.core import run_source

class ToolsPayment(unittest.TestCase):
    def test_formatter(self):
        src='السلام عليكم\nدالة جمع(أ،ب) {\nارجع أ+ب\n}\n'
        out=format_source(src)
        self.assertIn('    ارجع أ + ب', out)
        self.assertEqual(out, format_source(out))
    def test_linter(self):
        codes={i.code for i in lint_source('عرّف س = 1  \n')}
        self.assertTrue({'مسافة-زائدة','غير-مستخدم','تحية'} <= codes)
    def test_debugger(self):
        r=SadDebugger([3]).run('السلام عليكم\nعرّف س = 2\nاطبع(س + 3)\n')
        self.assertEqual(r['breakpoint_hits'],[3]); self.assertEqual(r['variables']['س'],2)
        self.assertIn('5',r['output'])
    def test_package_manager(self):
        with tempfile.TemporaryDirectory() as d:
            init_package(d,'مشروعي')
            lib=os.path.join(d,'مكتبتي.sad'); open(lib,'w',encoding='utf-8').write('دالة واحد() { ارجع 1 }\n')
            add_dependency(d,'مكتبتي','مكتبتي.sad')
            self.assertEqual(install_dependencies(d),['مكتبتي'])
            self.assertTrue(os.path.exists(os.path.join(d,'مكتبات_المشروع','مكتبتي.sad')))
    def test_payment_links(self):
        self.assertIn('amount=49.90',paypal_checkout_link('shop@example.com','منتج',49.9))
        self.assertEqual(paypal_me_link('ahmed',10,'eur'),'https://www.paypal.com/paypalme/ahmed/10.00EUR')
        self.assertIn('client_reference_id=1',stripe_payment_link('https://buy.stripe.com/test','a@b.com','1'))
        with self.assertRaises(ValueError): stripe_payment_link('https://evil.example/x')
        with self.assertRaises(ValueError): paypal_checkout_link('shop@example.com','x',0)
    def test_webhook(self):
        import hashlib,hmac
        sig=hmac.new(b'secret',b'{}',hashlib.sha256).hexdigest()
        self.assertTrue(verify_webhook_hmac(b'{}',sig,'secret'))
    def test_sad_payment_library(self):
        out=[]; run_source('استورد دفع\nاطبع(دفع.نسّق_مبلغ(1.5))',out=out.append)
        self.assertEqual(out,['1.50'])
if __name__=='__main__': unittest.main()
