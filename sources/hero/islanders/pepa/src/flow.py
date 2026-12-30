# flow.py : where Pepa's hair begins and where it runs to (mm on head A). used by the skin painter and by the hair builder
import numpy as np
HL=([0,14,30,46,58,68,78,88,97,104,109,115,122,130,142,158,176,200,236],[1753.5,1753.5,1752.5,1748,1740.5,1730.5,1719,1706,1693,1682,1684,1697,1708,1711,1705,1689,1672,1658,1650])      # |s| on the unrolled head, height z
BUN=(0,66,1806)      # the root of the bun
def hairline0(s): return np.interp(np.abs(s),*HL_)      # the older, flatter line: skull.py still fits the smooth skull with it, so bun, ribbon and clothes keep their places
HL_=HL; HL=([0,10,20,30,40,50,60,70,80,88,97,104,109,115,122,130,142,158,176,200,236],[1759.5,1761,1762,1760.5,1755.5,1748,1740.5,1731.5,1718.5,1706.5,1693,1682,1684,1697,1708,1711,1705,1689,1672,1658,1650])      # the line that is seen: a round arch with a hint of a point in the middle, higher at the temples
def hairline(s): return np.interp(np.abs(s),*HL)+1.5*np.sin(np.asarray(s)/9.5+.6)*np.exp(-(np.asarray(s)/75.)**4)      # not quite even

