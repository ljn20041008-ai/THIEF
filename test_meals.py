import unittest
from canteen import *
class Meals(unittest.TestCase):
 def test_prices(self):
    for price in range(5,19):
        c=Canteen({'菜':dict(price=price,stock=1)})
        c.order(1,660,'菜')
        self.assertFalse(c.deliver(1,662,20))
        self.assertEqual(c.income,0)
        self.assertEqual(c.deliver(1,663,20)['Wealth'],-price)
        self.assertFalse(c.deliver(1,663,20))
        self.assertEqual(c.income,price)
 def test_failed(self):
    for stock,made,cash in [(0,True,18),(1,False,18),(1,True,4)]:
        c=Canteen({'菜':dict(price=5,stock=stock)})
        c.order(1,960,'菜')
        self.assertFalse(c.deliver(1,963,cash,made))
        self.assertEqual((c.income,c.menu['菜']['stock']),(0,stock))
 def test_breakfast(self):
    c=Canteen({'饭':dict(price=7,stock=1,breakfast=True)})
    c.order(1,360,'饭',540)
    self.assertFalse(c.deliver(1,540,7))
    self.assertEqual(c.deliver(1,543,7)['Wealth'],-7)
    for t in [420,840,1140]:self.assertFalse(counter_open(t))
 def test_special(self):
    c=Canteen({k:dict(price=20,stock=5,special=True) for k in '甲乙'})
    for i,n in enumerate('甲乙甲甲甲'):
        c.order(i,660,n)
        self.assertEqual(bool(c.deliver(i,663,30)),i in (0,2,3))
 def test_effect(self):
    effect=dict(Hunger=-37,Energy=4)
    self.assertFalse(meal_effect(9,effect))
    self.assertEqual(meal_effect(10,effect),effect)
    self.assertEqual(meal_effect(10,effect,dict(Energy=2)),dict(Energy=2))
