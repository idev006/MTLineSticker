"""Explicit source-bound color deletion; no implicit whole-image permission."""
import cv2
import numpy as np


def validate_rules(rules):
    if type(rules) is not list:
        raise ValueError('Scoped cleanup rules must be a list')
    for rule in rules:
        if not isinstance(rule,dict) or set(rule)!={'source','frame','crop','color','tolerance','polygons'}:
            raise ValueError('Invalid scoped cleanup rule')
        if not isinstance(rule['source'],str) or len(rule['source'])!=64 or any(c not in '0123456789abcdef' for c in rule['source']):
            raise ValueError('Invalid cleanup source hash')
        if type(rule['frame']) is not int or rule['frame']<1:
            raise ValueError('Invalid cleanup frame')
        for key,size in (('crop',4),('color',3)):
            values=rule[key]
            if type(values) is not list or len(values)!=size or any(type(v) is not int or v<0 for v in values):
                raise ValueError('Invalid cleanup '+key)
        if min(rule['crop'][2:])<1 or max(rule['color'])>255:
            raise ValueError('Invalid cleanup dimensions or color')
        if type(rule['tolerance']) is not int or not 0<=rule['tolerance']<=255:
            raise ValueError('Cleanup tolerance must be 0-255')
        if type(rule['polygons']) is not list:
            raise ValueError('Invalid allowed-delete polygons')
        w,h=rule['crop'][2:]
        for polygon in rule['polygons']:
            if type(polygon) is not list or len(polygon)<3:
                raise ValueError('Allowed-delete polygon needs at least 3 points')
            for point in polygon:
                if type(point) is not list or len(point)!=2 or any(type(v) is not int for v in point) or not (0<=point[0]<w and 0<=point[1]<h):
                    raise ValueError('Allowed-delete point outside crop')
            vertices=np.asarray(polygon,dtype=float)
            if np.linalg.matrix_rank(vertices-vertices[0])<2:
                raise ValueError('Allowed-delete polygon must enclose an area')


def deletion_mask(crop, rules, source, frame, bounds, protected=()):
    validate_rules(rules)
    h,w=crop.shape[:2]
    removal=np.zeros((h,w),bool)
    rgb=crop[...,:3][...,::-1].astype(np.float32)
    for rule in rules:
        if rule['source']!=source:
            raise ValueError('Cleanup source changed; clear or redraw allowed-delete areas')
        if rule['frame']!=frame:
            continue
        if rule['crop']!=list(bounds):
            raise ValueError('Cleanup crop changed; clear or redraw allowed-delete areas')
        allowed=np.zeros((h,w),np.uint8)
        for polygon in rule['polygons']:
            cv2.fillPoly(allowed,[np.array(polygon,np.int32)],1)
        removal |= (allowed>0)&(np.linalg.norm(rgb-np.array(rule['color']),axis=2)<=rule['tolerance'])
    protection=np.zeros((h,w),np.uint8)
    for x,y,radius in protected:
        cv2.circle(protection,(x,y),radius,1,-1)
    removal &= protection==0
    if crop.shape[2]==4:
        removal &= crop[...,3]>0
    return removal


def apply_cleanup(crop, rules, source, frame, bounds, protected=()):
    mask=deletion_mask(crop,rules,source,frame,bounds,protected)
    result=crop.copy()
    if result.shape[2]==3:
        result=np.dstack((result,np.full(result.shape[:2],255,np.uint8)))
    result[mask,3]=0
    return result,int(mask.sum())
