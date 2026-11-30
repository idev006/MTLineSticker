"""Conservative, alpha-only exterior haze candidates; no UI or file I/O."""
import cv2
import numpy as np


WARNING = ('Possible background haze is heuristic. Detached translucent artwork may be removed; '
           'use Protect and Compare source pixels. Guarded fringe and enclosed haze may remain.')


def validate_haze_options(config):
    if type(config.alpha_haze_cleanup) is not bool:
        raise ValueError('Alpha haze cleanup must be boolean')
    for key, low, high in (('alpha_haze_threshold',1,96),('alpha_haze_guard',1,12)):
        value=getattr(config,key)
        if type(value) is not int or not low<=value<=high:
            raise ValueError(f'{key} must be {low}-{high}')


def haze_candidates(image, threshold=48, guard=2, protected=()):
    """Return conservative source-coordinate mask and an advisory report.

    Channel order is irrelevant: only alpha is examined, RGB is never changed.
    Fully low-alpha content cannot establish a background/foreground distinction.
    """
    if type(threshold) is not int or not 1<=threshold<=96:
        raise ValueError('Haze threshold must be 1-96')
    if type(guard) is not int or not 1<=guard<=12:
        raise ValueError('Haze guard must be 1-12')
    if image.ndim!=3 or image.shape[2] not in (3,4) or image.dtype!=np.uint8 or not image.size:
        raise ValueError('Expected nonempty uint8 RGB/RGBA image')
    mask=np.zeros(image.shape[:2],bool)
    report={'status':'no_alpha','candidate_pixels':0,'removed_pixels':0,
            'remaining_low_alpha_pixels':0,'threshold':threshold,'guard':guard,'warning':''}
    if image.shape[2]!=4: return mask,report
    alpha=image[...,3]
    low=(alpha>0)&(alpha<=threshold)
    report['remaining_low_alpha_pixels']=int(low.sum())
    report['status']='no_low_alpha'
    if not low.any(): return mask,report
    if np.count_nonzero(alpha>=224)<max(64,int(np.ceil(alpha.size*.01))):
        report.update(status='insufficient_foreground',warning='No reliable opaque foreground core; cleanup skipped. '+WARNING)
        return mask,report
    blocked=cv2.dilate((alpha>threshold).astype(np.uint8),
                      np.ones((guard*2+1,guard*2+1),np.uint8)).astype(bool)
    protection=np.zeros(alpha.shape,np.uint8)
    for x,y,radius in protected:
        cv2.circle(protection,(int(x),int(y)),int(radius),1,-1)
    allowed=((alpha<=threshold)&~blocked&(protection==0)).astype(np.uint8)
    _,labels=cv2.connectedComponents(allowed,connectivity=4)
    ids=np.unique(np.concatenate((labels[0],labels[-1],labels[:,0],labels[:,-1])))
    ids=ids[ids!=0]
    mask=np.isin(labels,ids)&low
    count=int(mask.sum())
    report.update(status='possible_haze' if count else 'no_exterior_candidate',candidate_pixels=count,
                  warning=WARNING if count else '')
    return mask,report


def clean_alpha_haze(image, threshold=48, guard=2, protected=(), enabled=False):
    mask,report=haze_candidates(image,threshold,guard,protected)
    result=image.copy()
    if enabled and report['candidate_pixels']:
        result[...,3][mask]=0
        report.update(status='cleaned_review_required',removed_pixels=report['candidate_pixels'],
                      remaining_low_alpha_pixels=report['remaining_low_alpha_pixels']-report['candidate_pixels'])
    return result,report
