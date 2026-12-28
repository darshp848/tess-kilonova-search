"""Read the selected detector from a TESSCut ZIP without extracting archive paths."""
import io,zipfile,hashlib
from astropy.io import fits

def open_detector(path,det=None):
    with zipfile.ZipFile(path) as z:
        files=z.infolist()
        if len(files)==1:
            h=fits.open(path)
            if det is not None and detector(h)!=det:
                h.close()
                raise ValueError(f'{path} has no cutout for detector {det}')
            return h
        if not det:
            raise ValueError(f'{path} contains multiple members, specify the detector')
        found=[]
        for f in files:
            if not f.filename.lower().endswith('.fits'):continue
            if f.file_size>300000000:raise ValueError('oversize FITS member')
            with z.open(f) as data:
                header=fits.Header.fromfile(data)
            if f"{header['CAMERA']}-{header['CCD']}"==det:found.append(f)
        if len(found)!=1:raise ValueError(f'{path} has {len(found)} members for {det}')
        raw=z.read(found[0])
        h=fits.open(io.BytesIO(raw),memmap=False)
        h.cutout_member=dict(name=found[0].filename,sha256=hashlib.sha256(raw).hexdigest(),
                             archive_members=[f.filename for f in files])
        return h

def detector(h):
    return f"{h[0].header['CAMERA']}-{h[0].header['CCD']}"
