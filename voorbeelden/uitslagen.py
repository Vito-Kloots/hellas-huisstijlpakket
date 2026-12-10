"""Uitslagen weekend 5-6 dec 2026. Voorbeeld: uitslagen uit HandbalNL-screenshots, verdeeld over slides per dag."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit')); import hellas_posts as k
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'posts')
ZA = [('HS1', 'DWS – Hellas', '29–39'), ('DS1', 'Habo \'95 – Hellas', '22–23'), ('HS2', 'Oliveo – Hellas', '31–28'),
      ('HS3', 'UniVerde – Hellas', '21–32'), ('D2', 'Quintus – Hellas', '23–28'), ('DC1', 'JuRo Unirek/VZV – Hellas', '16–23'),
      ('D3', 'Ventura – Hellas', '31–23')]
ZO = [('DS2', 'Hellas – DWS', '33–19'), ('HA1', 'Dynamico – Hellas', '28–33'), ('DA1', 'Hellas – Stompwijk \'92', '30–24'),
      ('HC1', 'Tachos/Witte Ster – Hellas', '40–29'), ('HC2', 'Hellas – Twist', '30–26'), ('DC2', 'Ventura – Hellas', '16–27'),
      ('DB1', 'TOGB – Hellas', '17–13'), ('DS4', 'Hellas – Quintus', '14–33'), ('D5', 'Hellas – Westland Adviesgroep/VELO', '26–7'),
      ('HB', 'WHC & Hellas – UniVerde', '37–23')]
delen = []
for dag, regels, datum in (('zaterdag', ZA, '5 december'), ('zondag', ZO, '6 december')):
    aantal = -(-len(regels) // 6); per = -(-len(regels) // aantal)
    stukken = [regels[i:i + per] for i in range(0, len(regels), per)]
    for n, s in enumerate(stukken): delen.append((dag, datum, s, n, len(stukken)))
for i, (dag, datum, s, n, tot) in enumerate(delen):
    voet = 'Alle uitslagen in de HandbalNL-app' if i == len(delen) - 1 else ('Swipe voor meer →' if delen[i + 1][0] == dag else 'Swipe voor zondag →')
    sub = f'{datum} · {n + 1}/{tot}' if tot > 1 else datum
    k.uitslagen(s, sub, kop=dag.capitalize(), voet=voet).convert('RGB').save(f'{O}/uitslagen-{i + 1}-{dag}.jpg', quality=92)
print(len(delen), 'slides')
