"""ZIP member selection tests using synthetic, non-science FITS headers."""
import io,unittest,tempfile,zipfile,hashlib
from pathlib import Path
from astropy.io import fits
from cutout_reader import open_detector,detector

class TestCutouts(unittest.TestCase):
    def make(self,detectors):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'cutout.zip'
        with zipfile.ZipFile(self.path,'w',zipfile.ZIP_DEFLATED) as z:
            for i,(camera,ccd) in enumerate(detectors):
                b=io.BytesIO()
                h=fits.PrimaryHDU()
                h.header['CAMERA']=camera
                h.header['CCD']=ccd
                h.writeto(b)
                z.writestr(f'{i}.fits',b.getvalue())
        return hashlib.sha256(b.getvalue()).hexdigest()
    def test_single(self):
        self.make([(1,2)])
        with open_detector(self.path,'1-2') as h:
            self.assertEqual(detector(h),'1-2')
            self.assertFalse(hasattr(h,'cutout_member'))
        with self.assertRaises(ValueError):open_detector(self.path,'2-3')
    def test_overlap(self):
        sha=self.make([(1,2),(2,3)])
        with open_detector(self.path,'2-3') as h:
            self.assertEqual(detector(h),'2-3')
            self.assertEqual(h.cutout_member['name'],'1.fits')
            self.assertEqual(h.cutout_member['sha256'],sha)
        with self.assertRaises(ValueError):open_detector(self.path)
        with self.assertRaises(ValueError):open_detector(self.path,'3-4')
    def test_duplicate(self):
        self.make([(2,3),(2,3)])
        with self.assertRaises(ValueError):open_detector(self.path,'2-3')
