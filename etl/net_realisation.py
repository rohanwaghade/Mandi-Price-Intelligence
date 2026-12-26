"""Day 7: net-realisation calculator — the cost side of "Move".

A mandi paying more only wins if it still wins after transport,
commission and quality/moisture deductions. All cost inputs are the
farmer's own (defaults are illustrative, labelled as such in the app);
nothing here invents a distance or a rate.
"""


def net_price(modal_price, transport_rs_per_quintal=0.0,
              commission_pct=0.0, deduction_pct=0.0):
    """Net Rs/quintal after transport, commission and deduction.

    Commission and deduction apply to the modal price; transport is a
    flat Rs/quintal. Returns the breakdown so the UI can show its work.
    """
    if modal_price is None or modal_price < 0:
        raise ValueError('modal_price must be a non-negative number')
    for name, value in (('transport_rs_per_quintal', transport_rs_per_quintal),
                        ('commission_pct', commission_pct),
                        ('deduction_pct', deduction_pct)):
        if value < 0:
            raise ValueError(f'{name} cannot be negative')
    if commission_pct + deduction_pct >= 100:
        raise ValueError('commission + deduction cannot reach 100%')
    commission = modal_price * commission_pct / 100.0
    deduction = modal_price * deduction_pct / 100.0
    net = modal_price - transport_rs_per_quintal - commission - deduction
    return {
        'modal_price': modal_price,
        'transport_rs_per_quintal': transport_rs_per_quintal,
        'commission_rs': round(commission, 2),
        'deduction_rs': round(deduction, 2),
        'net_rs_per_quintal': round(net, 2),
    }


def compare_markets(local, other, quantity_quintals=1.0):
    """Local vs other mandi, each a net_price() breakdown dict.

    verdict is MOVE only when the other mandi's net beats local net;
    a higher modal price that costs erase is a STAY.
    """
    if quantity_quintals <= 0:
        raise ValueError('quantity_quintals must be positive')
    gain_per_quintal = round(
        other['net_rs_per_quintal'] - local['net_rs_per_quintal'], 2)
    return {
        'local_net_rs_per_quintal': local['net_rs_per_quintal'],
        'other_net_rs_per_quintal': other['net_rs_per_quintal'],
        'gain_rs_per_quintal': gain_per_quintal,
        'gain_total_rs': round(gain_per_quintal * quantity_quintals, 2),
        'quantity_quintals': quantity_quintals,
        'verdict': 'MOVE' if gain_per_quintal > 0 else 'STAY',
    }


def break_even_modal(local_net_rs_per_quintal, transport_rs_per_quintal=0.0,
                     commission_pct=0.0, deduction_pct=0.0):
    """Modal price another mandi must pay to match local net, given costs.

    net = modal * (1 - (commission+deduction)/100) - transport
    => modal = (local_net + transport) / (1 - (commission+deduction)/100)
    """
    keep = 1.0 - (commission_pct + deduction_pct) / 100.0
    if keep <= 0:
        raise ValueError('commission + deduction cannot reach 100%')
    if transport_rs_per_quintal < 0:
        raise ValueError('transport_rs_per_quintal cannot be negative')
    return round((local_net_rs_per_quintal + transport_rs_per_quintal) / keep, 2)
