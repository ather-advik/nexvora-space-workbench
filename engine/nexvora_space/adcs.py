"""Simple actuator identification from supplied telemetry; not flight hardware qualification."""
import numpy as np

def identify(time_s, command_deg, measured_deg):
    t=np.asarray(time_s,float); u=np.asarray(command_deg,float); y=np.asarray(measured_deg,float)
    if len(t)<8 or len(t)!=len(u) or len(t)!=len(y) or np.any(np.diff(t)<=0): raise ValueError("need >=8 aligned samples with increasing time")
    # First-order discrete ARX: y[k] = a*y[k-1] + b*u[k-1] + c
    X=np.column_stack((y[:-1],u[:-1],np.ones(len(y)-1))); coef=np.linalg.lstsq(X,y[1:],rcond=None)[0]
    pred=X@coef; obs=y[1:]; ss=np.sum((obs-pred)**2); denom=np.sum((obs-obs.mean())**2)
    vel=np.gradient(y,t); vel_pred=np.gradient(np.r_[y[0],pred],t)
    return {"a":float(coef[0]),"b":float(coef[1]),"bias":float(coef[2]),"r2":float(1-ss/denom if denom else 0),"velocity_rmse_deg_s":float(np.sqrt(np.mean((vel[1:]-vel_pred[1:])**2))),"samples":len(t),"classification":"simulated_or_user_supplied"}
