// Bends bones on top of a running clip: arms that reach for a point, sitting. axis = in the world.
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.
/* ---------- bodies: bend bones on top of the recorded movements ---------- */
const V3 = (x, y, z) => new THREE.Vector3(x, y, z), UP = V3(0, 1, 0), clamp = (v, a, b) => Math.max(a, Math.min(b, v)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
const bent = [], _pq = new THREE.Quaternion(), _rq = new THREE.Quaternion(), _gq = new THREE.Quaternion(), _bx = V3(), _ba = V3(), _bb = V3(), _bc = V3(), _bv = V3();
function unbend() { for (const b of bent) { b.quaternion.copy(b.userData.q0); b.userData.bent = false; } bent.length = 0; }
function turnBone(b, axis, ang) {   // axis in world space
  if (!b || Math.abs(ang) < 1e-4) return; if (!b.userData.bent) { b.userData.bent = true; (b.userData.q0 = b.userData.q0 || new THREE.Quaternion()).copy(b.quaternion); bent.push(b); }
  b.parent.getWorldQuaternion(_pq); _bx.copy(axis).applyQuaternion(_pq.invert()).normalize(); b.quaternion.premultiply(_rq.setFromAxisAngle(_bx, ang));
}
const sideAxis = c => V3(1, 0, 0).applyQuaternion(c.root.getWorldQuaternion(_gq));
function handTo(c, side, target, w = 1) {   // reach for a point: elbow and shoulder take turns
  const u = c.bones['upperarm_' + side], f = c.bones['lowerarm_' + side], h = c.bones['hand_' + side]; if (!u || !f || !h || w <= 0) return;
  for (let i = 0; i < 3; i++) for (const b of [f, u]) { b.getWorldPosition(_ba); h.getWorldPosition(_bb).sub(_ba); _bc.copy(target).sub(_ba); const l = _bb.length() * _bc.length(); if (l < 1e-6) continue; const a = Math.acos(clamp(_bb.dot(_bc) / l, -1, 1)); if (a > .003) turnBone(b, _bv.crossVectors(_bb, _bc).normalize(), a * w); }
}
function sit(c, lean = 0) { const X = sideAxis(c); for (const s of 'lr') { turnBone(c.bones['thigh_' + s], X, -1.42); turnBone(c.bones['calf_' + s], X, 1.45); } turnBone(c.bones.spine_01, X, lean); }
