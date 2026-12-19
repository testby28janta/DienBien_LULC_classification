"""Thử tách loại rừng (theo mã lô 2024) trên ảnh 2026: RF, kiểm định chéo theo khối 5 km."""
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import f1_score, confusion_matrix
z = np.load('/home/claude/data/obia_final/objects.npz', allow_pickle=True); X = z['X']; f = list(z['feat_names']); g = z['blk_hash']
dom = np.load('obj_dom.npy'); pur = np.load('obj_pur.npy')
ok = (pur >= 0.8) & (X[:, f.index('NDVI_dry_mean')] >= 6200) & (X[:, f.index('BSI_dry_mean')] < -1000)
SCHEMES = {
 'A_7nhom': {1: [1, 14, 15], 2: [16], 3: [17], 4: [18], 5: [40, 41, 42, 43], 6: [54, 57, 59, 60], 7: [65, 70, 75]},
 'B_4nhom': {1: [1, 14, 15, 16, 17, 18], 2: [40, 41, 42, 43], 3: [54, 57, 59, 60], 4: [65, 70, 75]},
 'C_tru_luong': {1: [1, 14, 15], 2: [16], 3: [17, 18]},
 'D_3nhom': {1: [1, 14, 15, 16, 17, 18, 40, 41, 42, 43], 2: [54, 57, 59, 60], 3: [65, 70, 75]},
}
rng = np.random.default_rng(0)
for name, sc in SCHEMES.items():
    y = np.zeros(len(dom), int)
    for k, codes in sc.items(): y[np.isin(dom, codes) & ok] = k
    idx = np.concatenate([rng.permutation(np.flatnonzero(y == k))[:3000] for k in sc])
    pred = np.zeros(len(idx), int)
    for tr, te in GroupKFold(5).split(idx, groups=g[idx]):
        m = RandomForestClassifier(200, class_weight='balanced_subsample', n_jobs=1, random_state=0, min_samples_leaf=2).fit(X[idx[tr]], y[idx[tr]])
        pred[te] = m.predict(X[idx[te]])
    yt = y[idx]
    print(name, {k: int((y == k).sum()) for k in sc}, 'macroF1 %.3f' % f1_score(yt, pred, average='macro'))
    print('  F1 theo nhóm:', dict(zip(sc, np.round(f1_score(yt, pred, average=None), 3))))
    print(confusion_matrix(yt, pred))
