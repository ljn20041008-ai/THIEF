def trigger(own, estimate, eligible, roll):
    return eligible and estimate is not None and 2*estimate>3*own and roll<80

def success(triggered, still_valid, roll):
    return triggered and still_valid and roll<70

def volunteer(rep, accepted, already_paid):
    return min(100,rep+5) if accepted and not already_paid else rep

if __name__=='__main__':
    for a,b,eligible,expected in [(100,150,True,0),(100,151,True,5600),(0,0,True,0),(0,1,True,5600),(10,None,True,0),(10,50,False,0)]:
        pairs=sum(success(trigger(a,b,eligible,i),True,j) for i in range(100) for j in range(100))
        assert pairs==expected
        print(a,b,eligible,pairs)
    assert not success(True,False,0)
    assert volunteer(30,True,False)==35 and volunteer(35,True,True)==35 and volunteer(30,False,False)==30
