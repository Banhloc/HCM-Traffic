"""Method illustration only. No observations loaded."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely.ops import nearest_points
from scope import AUDIT, geometry, select

paths, lines = geometry()
s = select(lines)
navy, teal, orange = '#132f49','#007a73','#c14819'
plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'text.color':navy})
fig = plt.figure(figsize=(12,8))
ax = fig.add_axes([.064,.13,.69,.72])
ax.set(xlim=(675,698.5),ylim=(1190,1206),aspect='equal',facecolor='#f3f7f8')
ax.ticklabel_format(useOffset=False)
ax.tick_params(colors='#526e80',length=0,pad=6,labelsize=9)
ax.set_axisbelow(True)
ax.grid(color='white',lw=1.2)
for side in ax.spines.values():
    side.set_visible(False)
fig.text(.064,.933,'Phạm vi nghiên cứu giao thông tại TP.HCM',size=23,weight='bold')
fig.text(.065,.886,'Phân nhóm 13 hướng tuyến theo khoảng cách ngắn nhất giữa các đường hình học',size=12)
for k,g in lines.items():
    x,y=g.xy
    ax.plot([v/1000 for v in x],[v/1000 for v in y],color=teal if k in s['selected'] else orange,
            lw=3.3,solid_capstyle='round',zorder=4)
_,a,b=s['mst_m_from_to'][-1]
p,q=nearest_points(lines[a],lines[b])
ax.plot([p.x/1000,q.x/1000],[p.y/1000,q.y/1000],ls='--',color=orange,lw=1.6)
ax.text(692.65,1199.45,'12,524 km',rotation=48,ha='center',va='center',color=orange,
        weight='bold',bbox=dict(color='#f3f7f8',pad=3))
for x,y,label in [(677.9,1196.1,'Phan Văn Hớn\nTrường Chinh'),(683,1200.4,'Gò Vấp · 7 hướng'),
                  (688.3,1193.3,'Điện Biên Phủ'),(682,1191.35,'Trương Định')]:
    ax.text(x,y,label,ha='center',size=10,weight='bold')
ax.text(696,1204,'Lê Quý Đôn',color=orange,weight='bold',ha='right')
ax.text(676,1204,'Bắc\n↑',size=13,ha='center')
ax.plot([693,696],[1191,1191],lw=3,color=navy)
ax.text(694.5,1191.35,'3 km',ha='center')
for y,c,n,txt in [(.76,teal,'12 hướng','Giữ trong phạm vi chính'),(.57,orange,'1 hướng','Loại khỏi phạm vi'),(.36,navy,'7,526 km','Bước nhảy lớn nhất\ntrên cây khung nhỏ nhất')]:
    fig.text(.778,y,n,color=c,size=19,weight='bold')
    fig.text(.778,y-.045,txt,va='top',size=11,linespacing=1.5)
fig.text(.778,.145,'Nét đứt biểu diễn cạnh bị cắt,\nkhông phải lộ trình di chuyển.',size=9)
fig.text(.065,.045,'Nguồn hình học © OpenStreetMap contributors  •  UTM 48N (EPSG:32648), trục tính bằng km  •  DS111',size=10)
fig.savefig(AUDIT/'study_scope.png',dpi=300)
fig.savefig(AUDIT/'study_scope.pdf',metadata={'CreationDate':None})
