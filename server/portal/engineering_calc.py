#!/usr/bin/env python3
"""CT Engineering deterministic calculations. SI inputs, no model code execution."""
import argparse
import json
import math

E24 = (10,11,12,13,15,16,18,20,22,24,27,30,33,36,39,43,47,51,56,62,68,75,82,91)

def number(value, name, low, high):
    if type(value) not in (int,float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be a finite number in [{low}, {high}]")
    return float(value)

def led_series(v_supply_min, v_supply_max, vf_min, vf_max, current_max_a,
               count=1, resistor_tolerance_pct=5, power_fraction=0.5):
    """Conservative static resistor sizing over specified independent bounds."""
    smin=number(v_supply_min,"v_supply_min",0.01,60)
    smax=number(v_supply_max,"v_supply_max",smin,60)
    fmin=number(vf_min,"vf_min",0.01,20)
    fmax=number(vf_max,"vf_max",fmin,20)
    imax=number(current_max_a,"current_max_a",0.0001,5)
    if type(count) is not int or not 1<=count<=50:
        raise ValueError("count must be integer 1..50")
    tol=number(resistor_tolerance_pct,"resistor_tolerance_pct",0,20)/100
    fraction=number(power_fraction,"power_fraction",0.1,1)
    headroom=smax-count*fmin
    if headroom<=0:
        raise ValueError("Supply cannot forward-bias the string under specified bounds")
    required=headroom/imax/(1-tol)
    r=next((x*10**e for e in range(-4,7) for x in E24 if x*10**e>=required),None)
    if r is None:raise ValueError("Resistor outside supported E24 range")
    rmin,rmax=r*(1-tol),r*(1+tol)
    i_max=headroom/rmin
    i_min=max(0,smin-count*fmax)/rmax
    p_max=headroom**2/rmin
    return {"tool":"led_series","status":"CALCULATED_NOT_HARDWARE_VALIDATED",
            "resistance_ohm":r,"minimum_nominal_resistance_ohm":required,
            "current_min_a":i_min,"current_max_a":i_max,
            "resistor_worst_power_w":p_max,"minimum_resistor_rating_w":p_max/fraction,
            "low_voltage_headroom_v":smin-count*fmax,
            "topology":"VS+ -> R1 -> LED1 anode ... LEDn cathode -> GND",
            "assumptions":["Static specified Vf bounds at all relevant temperatures and currents",
                "One series string; each parallel string needs its own limiter",
                "Resistor rating requires datasheet ambient/installation derating",
                "Check LED maximum current and cooling; constant-current driver preferred"]}

def dcir(v_before,v_after,i_before,i_after):
    a=number(v_before,"v_before",0,1000);b=number(v_after,"v_after",0,1000)
    x=number(i_before,"i_before",-10000,10000);y=number(i_after,"i_after",-10000,10000)
    if y<=x or b>a:raise ValueError("Expected increasing discharge current and non-increasing voltage")
    return {"dcir_mohm":1000*(a-b)/(y-x)}

def shunt(resistance_mohm,current_a):
    r=number(resistance_mohm,"resistance_mohm",0.000001,100000)/1000
    i=number(current_a,"current_a",-10000,10000)
    return {"voltage_mv":i*r*1000,"power_w":i*i*r}

def optics(distance_mm,pixel_a,pixel_b,displacement_px):
    d=number(distance_mm,"distance_mm",0.000001,100000)
    a=number(pixel_a,"pixel_a",-1e7,1e7);b=number(pixel_b,"pixel_b",-1e7,1e7)
    p=number(displacement_px,"displacement_px",-1e7,1e7)
    if a==b:raise ValueError("Calibration pixels must differ")
    scale=d*1000/abs(b-a)
    return {"um_per_px":scale,"displacement_um":p*scale}

def rc_ratio(spur,pinion,internal_ratio,diameter_mm):
    if any(type(x) is not int or not 1<=x<=1000 for x in (spur,pinion)):
        raise ValueError("Gear teeth must be positive integers")
    f=spur/pinion*number(internal_ratio,"internal_ratio",0.01,100)
    return {"fdr":f,"rollout_mm":math.pi*number(diameter_mm,"diameter_mm",0.01,1000)/f}

TOOLS={"led_series":led_series,"dcir":dcir,"shunt":shunt,"optics":optics,"rc_ratio":rc_ratio}

def dispatch(name,params):
    if not isinstance(name,str) or name not in TOOLS or not isinstance(params,dict):
        raise ValueError("Unsupported tool or parameters")
    try:return TOOLS[name](**params)
    except TypeError as e:raise ValueError("Missing or unexpected parameters") from e

def selftest():
    close=math.isclose
    a=led_series(11.4,12.6,2.8,3.4,.7)
    assert a["resistance_ohm"]==15 and a["current_max_a"]<=.7
    assert close(a["resistor_worst_power_w"],9.8**2/14.25)
    assert a["minimum_resistor_rating_w"]>13
    assert close(dcir(4.2,4.08,1,21)["dcir_mohm"],6)
    assert shunt(2,20)=={"voltage_mv":40.0,"power_w":.8}
    assert close(optics(2,100.25,500.75,.05)["displacement_um"],.24968789013732834)
    assert close(rc_ratio(72,30,1.9,63)["fdr"],4.56)
    # Independent extra inputs and invalid/edge conditions.
    assert close(dcir(3.9,3.8,2,12)["dcir_mohm"],10)
    assert shunt(5,-4)=={"voltage_mv":-20.0,"power_w":.08}
    assert close(optics(1,100,0,-.2)["displacement_um"],-2)
    assert close(rc_ratio(80,40,2,60)["rollout_mm"],15*math.pi)
    b=led_series(10,12,3,3.6,.5,count=3)
    assert b["current_min_a"]==0 and b["current_max_a"]<=.5
    for name,args in [("dcir",dict(v_before=4,v_after=3,i_before=2,i_after=2)),
                      ("shunt",dict(resistance_mohm=0,current_a=1)),
                      ("optics",dict(distance_mm=1,pixel_a=1,pixel_b=1,displacement_px=1)),
                      ("led_series",dict(v_supply_min=3,v_supply_max=3,vf_min=4,vf_max=4,current_max_a=.7)),
                      ("rc_ratio",dict(spur=True,pinion=30,internal_ratio=2,diameter_mm=60)),
                      ("unknown",{}),("shunt",dict(resistance_mohm=2,current_a=float("nan")))]:
        try:dispatch(name,args)
        except ValueError:continue
        raise AssertionError(name)
    print("PASS: deterministic calculations and invalid-input cases")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("tool",nargs="?",choices=sorted(TOOLS))
    p.add_argument("params",nargs="?")
    args=p.parse_args()
    if args.self_test:selftest()
    else:
        if not args.tool or args.params is None:p.error("tool and JSON parameters required")
        try:print(json.dumps(dispatch(args.tool,json.loads(args.params)),indent=2,allow_nan=False))
        except (ValueError,TypeError) as e:p.error(str(e))
