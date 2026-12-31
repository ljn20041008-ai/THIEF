def counter_open(minute):
    return any(a<=minute%1440 and minute%1440+3<=b for a,b in [(360,420),(660,840),(960,1140)])

class Canteen:
    def __init__(self,menu):
        self.menu=menu
        self.orders={}
        self.special={}
        self.income=0

    def order(self,key,minute,dish,pickup=None):
        if key in self.orders:
            return
        item=self.menu[dish]
        if pickup is None:
            if not counter_open(minute): return
            pickup=minute
        elif pickup<minute or not item.get('breakfast'): return
        self.orders[key]=(dish,pickup+3)

    def deliver(self,key,minute,cash,success=True):
        if key not in self.orders or minute<self.orders[key][1]:return {}
        name,_=self.orders.pop(key)
        item=self.menu[name]
        price=item['price']
        if not success or item['stock']<=0 or price>cash or price<=0:return {}
        if item.get('special'):
            day=minute//1440
            dish,count=self.special.get(day,(name,0))
            if dish!=name or count>=3:return {}
            self.special[day]=(name,count+1)
        elif not 5<=price<=18:return {}
        item['stock']-=1
        self.income+=price
        return dict(Wealth=-price,Inventory=['食物'],dish=name,delivered=minute)

def meal_effect(elapsed,ordinary,personal=None):
    if elapsed<10:return {}
    return ordinary if personal is None else personal
