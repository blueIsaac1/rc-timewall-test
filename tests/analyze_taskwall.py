import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import SCREENSHOTS_DIR

with open(os.path.join(SCREENSHOTS_DIR, 'taskwall_snapshot.html'), 'r', encoding='utf-8') as f:
    html = f.read()

# Procurar por iframes
iframes = re.findall(r'<iframe[^>]*src=[\'"]([^\'"]*)[\'"][^>]*>', html, re.IGNORECASE)
print(f"=== IFRAMES ENCONTRADOS: {len(iframes)} ===")
for iframe in iframes:
    print(f"  src: {iframe[:200]}")
print()

# Procurar por payout-button
payouts = re.findall(r'payout-button[^>]*', html)
print(f"=== PAYOUT-BUTTON: {len(payouts)} ocorrências ===")
for p in payouts[:5]:
    print(f"  {p[:150]}")
print()

# Procurar por offers-list-header-button
offers_btn = re.findall(r'offers-list-header-button[^>]*', html)
print(f"=== OFFERS-LIST-HEADER-BUTTON: {len(offers_btn)} ocorrências ===")
for b in offers_btn[:5]:
    print(f"  {b[:150]}")
print()

# Procurar por href com taskwall ou offer
hrefs = re.findall(r'href=[\'"]([^\'"]*(?:taskwall|offer|click)[^\'"]*)[\'"]', html, re.IGNORECASE)
print(f"=== HREFS COM taskwall/offer/click: {len(hrefs)} ===")
for h in hrefs[:10]:
    print(f"  {h[:200]}")
print()

# Procurar por data- attributes
data_attrs = re.findall(r'data-[a-z-]+', html)
unique_data = sorted(set(data_attrs))
print(f"=== DATA-ATTRIBUTES ÚNICOS ({len(unique_data)}) ===")
for d in unique_data[:30]:
    print(f"  {d}")
print()

# Procurar por como-ofertas ou oferta- ou offer-card
offer_classes = re.findall(r'class=[\'"]([^\'"]*(?:offer|offer-card|offer-item)[^\'"]*)[\'"]', html, re.IGNORECASE)
print(f"=== CLASSES COM 'offer': {len(offer_classes)} ===")
for c in offer_classes[:10]:
    print(f"  {c[:150]}")