from project import *
def targets():
    return pd.read_csv('cache/map33.csv.gz').iloc[:4]
if __name__=='__main__':
    guard=lock('tiles')
    for r in targets().itertuples():
        try:print(utc(),r.id,cut(r.ra,r.dec,33,21),flush=True)
        except Exception as e:print(utc(),r.id,repr(e),flush=True)
