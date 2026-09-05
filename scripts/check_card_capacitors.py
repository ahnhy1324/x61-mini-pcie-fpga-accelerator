"""Recompute MLCC screening from archived manufacturer curve points.

This is a sizing calculation, not a converter stability or ripple simulation.
Run using ordinary Python; no KiCad or plotting dependency is required.
"""
import json
from pathlib import Path

from card_capacitor_design import SELECTIONS


def interpolate(points, x):
    if x < points[0][0] or x > points[-1][0]:
        raise ValueError(f'Voltage {x} outside archived curve')
    for (a,b),(c,d) in zip(points,points[1:]):
        if a <= x <= c:
            return b+(d-b)*(x-a)/(c-a)
    return points[-1][1]


def main():
    root=Path(__file__).resolve().parents[1]
    report=json.loads((root/'docs/data/card-capacitor-characteristics.json').read_text(encoding='utf-8'))
    for group in report['groups']:
        result=0
        for ref in group['refs']:
            part=report['parts'][SELECTIONS[ref]]
            points=next(g['points'] for g in part['curves'] if g['kind']=='DCBias')
            kdc=1+interpolate(points,group['voltage'])/100
            result+=part['nominal_uf']*(1-part['tolerance'])*max(0,kdc-.05)*.85*.95*part['k_ac_screen']
        assert abs(result-group['screen_uf'])<.0001,group['name']
        criterion=group['screen_requirement_uf']
        if criterion is None:
            assert group['screen_pass'] is None
            status='NO SPECIFIED EFFECTIVE-C ACCEPTANCE CRITERION'
        else:
            assert result>=criterion,(group['name'],result,criterion)
            status=f'SCREEN {result:.3f} >= {criterion:g} uF'
            if group.get('criterion_origin') == 'project_target_from_nominal_recommendation':
                status+='; project screening target, not TI specified effective-C minimum'
        print(f'{group["name"]}: {result:.3f} uF; {status}')
    print('Typical curve sizing only. Combined conditions, lifetime, loop stability and ripple remain unverified.')


if __name__=='__main__':
    main()
