# paths.py : A = this head folder, S = the common work folder three levels above it; all scripts take their paths from here, so the folder can be moved
import os; A=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S=os.path.abspath(A+'/../../..')
