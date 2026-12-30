# skin_warm.py : last step of skin.py (it calls this file). hair painted on the skin that came out neutral grey looks blue under the sky: dark, colourless places get the warm brown of the hair. may run twice, warm places are left alone
import cv2,numpy as np; from paths import A
def warm():
    f=A+'/tex/skin.png'; q=cv2.imread(f).astype('f4'); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); mx,mn=q.max(2),q.min(2); sat=(mx-mn)/np.maximum(mx,1); w=(1-ss(.20,.34,sat))*(1-ss(120,165,mx)); w=cv2.GaussianBlur(w,(0,0),.8)[...,None]
    q=q*(1-w)+q*np.array([.80,.96,1.17],'f4')*w; cv2.imwrite(f,np.clip(q+.5,0,255).astype('u1')); print('warmed share of the picture',round(float((w>.5).mean()),3)); return w
if __name__=='__main__': warm()
