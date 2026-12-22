"""Writes videos.json (positions are in the figure's viewBox units; label text_xy is in output pixels)."""
import json, math
def arc(cx, cy, r, a0, a1, n=14):
    return [[round(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), 1), round(cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)), 1)] for i in range(n + 1)]
UP = [-20, 165, 750, 0]
V = [
 dict(id='map-hammer-curl', vo='hammer', title='HAMMER CURLS', side='front', crop=UP, crop_end=[10, 185, 720, 0], word_y=1600,
      music='01-arms-day.mp4',
      primary=[[61, None], [64, None]], secondary=[[26, None], [27, None]],
      labels=[dict(word=15, at=[525, 450], text_xy=[690, 560], anchor='right', text='BRACHIALIS\n(under the biceps)', primary=False),
              dict(word=17, at=[573, 585], text_xy=[800, 1300], anchor='right', text='BRACHIORADIALIS')],
      paths=[dict(pts=arc(178, 500, 185, 112, 232), period=2.4)],
      hl=['brachialis', 'brachioradialis', 'thickness', 'arm'], end_worked=['forearms', 'biceps'],
      sources='ExRx hammer curl: target brachioradialis; synergists brachialis, biceps. Neutral grip shifts work toward brachialis/brachioradialis (standard guidance).'),
 dict(id='map-lateral-raise', vo='lateral', title='LATERAL RAISES', side='front', crop=[-130, 150, 860, 0], crop_end=[-100, 165, 830, 0], word_y=1560,
      music='04-shoulder-day.mp4', oy=260,
      primary=[[37, {'x': [196, 246]}], [38, {'x': [530, 480]}]],
      labels=[dict(word=5, at=[522, 345], text_xy=[1050, 330], anchor='right', text='SIDE DELT')],
      paths=[dict(pts=arc(205, 345, 300, 110, 180), period=2.2), dict(pts=arc(521, 345, 300, 70, 0), period=2.2)],
      hl=['wider', 'side', 'delts', 'shoulder', 'height'], end_worked=['shoulders'],
      sources='ExRx dumbbell lateral raise: target lateral deltoid. Raise to about shoulder height (standard guidance).'),
 dict(id='map-romanian-deadlift', vo='rdl', title='ROMANIAN DEADLIFTS', side='back', crop=[850, 420, 1314, 0], crop_end=[870, 440, 1294, 0], word_y=1690,
      music='06-back-day-1hr.mp4',
      primary=[[k, None] for k in range(34, 42)] + [[29, None], [31, None]], secondary=[[17, None], [18, None]],
      labels=[dict(word=4, at=[1160, 870], text_xy=[1050, 1420], anchor='right', text='HAMSTRINGS'),
              dict(word=6, at=[1140, 700], text_xy=[1050, 820], anchor='right', text='GLUTES'),
              dict(word=7, at=[1049, 565], text_xy=[30, 430], anchor='left', text='LOWER BACK\n(holds you steady)', primary=False)],
      paths=[dict(pts=[[940, 640], [940, 1090]], period=2.6), dict(pts=[[1224, 640], [1224, 1090]], period=2.6)],
      hl=['hamstrings', 'glutes', 'hips', 'stretch', 'close'], end_worked=['hamstrings', 'glutes', 'lowerback'],
      sources='ExRx barbell straight-leg / Romanian deadlift: hamstrings and glutes, erector spinae stabilize. Hinge cues are standard coaching.'),
 dict(id='map-incline-press', vo='incline', title='INCLINE PRESS', side='front', crop=[60, 175, 670, 0], crop_end=[95, 195, 635, 0], word_y=1640,
      music='09-chest-day.mp4',
      primary=[[0, {'y': [317, 385]}], [1, {'y': [317, 385]}]], secondary=[[37, {'x': [278, 228]}], [38, {'x': [448, 498]}], [28, None], [29, None]],
      labels=[dict(word=10, at=[300, 345], text_xy=[30, 440], anchor='left', text='UPPER CHEST'),
              dict(word=13, at=[462, 335], text_xy=[1050, 440], anchor='right', text='FRONT DELT', primary=False),
              dict(word=16, at=[503, 455], text_xy=[1050, 1000], anchor='right', text='TRICEPS', primary=False)],
      inset=[dict(type='angle', xy=[90, 1420], word=19)],
      hl=['upper', 'chest', '30', 'degrees', 'incline'], end_worked=['chest', 'shoulders', 'triceps'],
      sources='Rodriguez-Ridao et al. 2020 (IJERPH 17:7339): 30 deg incline gave the most clavicular pec activation; steeper shifted toward anterior delt.'),
]
V.append({**[v for v in V if v['id']=='map-lateral-raise'][0], 'id': 'map-lateral-tips', 'vo': 'lateral-tips', 'hl': ['wrong', 'elbows', 'shoulder', 'height', 'lighter', 'slowly'], 'sources': 'Standard lateral raise cues (ExRx): lead with the elbows, raise to about shoulder height, controlled lowering. Free Kokoro voice (am_michael).'})
V.append({**[v for v in V if v['id']=='map-hammer-curl'][0], 'id': 'map-hammer-tips', 'vo': 'hammer-tips', 'hl': ['mistakes', 'swinging', 'elbows', 'bottom', 'pin', 'down'], 'sources': 'Standard hammer curl cues (ExRx): no swinging, elbows fixed at the sides, full range of motion. Free Kokoro voice.'})
V.append({**[v for v in V if v['id']=='map-incline-press'][0], 'id': 'map-incline-tips', 'vo': 'incline-tips', 'hl': ['steep', '30', 'degrees', 'upper', 'chest', 'delts'], 'inset': [], 'sources': 'Rodriguez-Ridao et al. 2020 (IJERPH 17:7339): 30 deg gave the most upper-chest activation; steeper angles shifted work to the front delts. Free Kokoro voice.'})
json.dump(V, open('videos.json', 'w'), indent=1)
