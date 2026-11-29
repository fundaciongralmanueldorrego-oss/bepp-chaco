import unittest
from unittest.mock import patch
import sync
class Tests(unittest.TestCase):
 def test_seed(self):
  cases=sync.load('experiences')['items'];sync.validate(cases);self.assertEqual(len(cases),12)
 def test_merge(self):
  a=sync.item('J-PAL','test A','https://www.povertyactionlab.org/evaluation/example');b=sync.item('J-PAL','test B','https://www.povertyactionlab.org/es/evaluation/example?lang=es');rows,logs=sync.merge([a],[],[('J-PAL',[b],None),('BID',[],'timeout')]);self.assertEqual(len(rows),1);self.assertEqual(logs[1]['status'],'error')
 def test_jpal(self):
  with patch.object(sync,'fetch',return_value='<a href="/evaluation/example-case">Evaluation of an example policy</a>'):self.assertEqual(len(sync.jpal()),1)
 def test_wb(self):
  with patch.object(sync,'fetch',return_value='{"documents":{"D1":{"display_title":"Example","url":"https://documents.worldbank.org/example"}}}'):self.assertEqual(len(sync.wb()),1)
 def test_bid(self):
  with patch.object(sync,'fetch',return_value='{"message":{"items":[{"DOI":"10.18235/123","title":["Example"]}]}}'):self.assertEqual(len(sync.bid()),1)
 def test_cippec(self):
  with patch.object(sync,'fetch',return_value='<a href="/publicacion/evaluacion-example/">Evaluación de un programa</a>'):self.assertEqual(len(sync.cippec()),1)
if __name__=='__main__':unittest.main()
