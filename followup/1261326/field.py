from acquire import *
url=dense['url'].replace('x=21&y=21','x=45&y=45')
if __name__=='__main__':
 for k,u in [('wide',url),('9',rec['url'])]:
  p=fetch(k+'.zip',u); print(k,sha(p.read_bytes()),flush=True)
