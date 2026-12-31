/* HFXU v3: aliases live in userN, their ownership and incompatible fields live here.
 * No table from a second game is needed by a reader. */
struct alias { u16 home, imported; u8 kind, u, g, fit; };
#include "shared_table.h"
#define N_GEAR 34
#define N_PETS 10
#define NATIVE 0x6c4
#define ITEM_MASK 0x71c
#define EXTENT 0x45c
#define PETS 0x8b00
#define TOTALS 0x8fb0

static u32 shared_end(const u8 *b) { return b[4]==3 ? PETS-12*rd16(b+EXTENT) : 0x6000; }
static u8 *hint(u8 *b,u32 n) { return b+PETS-12*(n+1); }
static u32 ticket(u32 i) { return i==7 ? 1873 : 1910+i; }
static u8 *stack_at(u8 *u,u32 n) { return u+(n<1400 ? 0x166+4*n : 0xcafc+4*(n-1400)); }

/* Only MH4U has this vacant waist. A second game's writer can leave it on
 * a hunter who has no Heavenfall bank. Never change selection inputs. */
void hf_clean_coil(u8 *u)
{
    for (u32 n=0;n<1514;n++) {
        u8 *p=u+(n<1500 ? C_BOX+n*28 : n<1507 ? 0x48+(n-1500)*28 : 0x12638+(n-1507)*28);
        if (p[0]==3 && rd16(p+2)==848) wr16(p+2,402);
    }
}

static int raw_relic(const u8 *p) { return *p>=7 && (p[16]&1); }

static int find_alias(const u8 *p, int jp, u32 sex)
{
    if (!*p || raw_relic(p)) return -1;
    for (int i=0;i<N_GEAR;i++) {
        const struct alias *a=aliases+i;
        if (*p==a->kind && rd16(p+2)==a->imported &&
            (a->imported<876 || (!jp && (a->home&1)==sex))) return i;
    }
    return -1;
}

static u32 grade(const struct alias *a) { return a->u<a->g ? a->u : a->g; }
static u32 sockets(const struct alias *a) {
    u32 u=a->fit&3, g=(a->fit>>2)&3;
    return u<g ? u : g;
}

static void owe(u8 *b, u32 i, u32 n)
{
    u8 *p=b+HF_DEBT+2*i;
    wr16(p,rd16(p)+n);
}

/* Set entries are requests, never inventory. Only real gear can create debt. */
static u32 trim(u8 *gems, u32 space, u8 *saved, u8 *bank)
{
    for (u32 k=0;k<6;k+=2) {
        u32 j=rd16(gems+k)&32767;
        if (!j || j>=290) continue;
        u32 width=stones[j]>>12;
        if (width<=space) space-=width;
        else {
            if (saved) wr16(saved+k,rd16(gems+k));
            if (bank) owe(bank,j,1);
            wr16(gems+k,0);
        }
    }
    return space;
}

static void project(u8 *p, int i, u8 *row, struct crc *c)
{
    const struct alias *a=aliases+i;
    wr16(p+2,a->home);
    row[0]=i+1;
    if (*p>=7) {
        row[1]=p[19]&192;
        p[19]&=63;
    } else if (p[1]>grade(a)) {
        row[1]=p[1];
        p[1]=grade(a);
    }
    trim(p+6,sockets(a),row+6,0);
    wr32(row+2,crc_of(c,p,28));
}

static int pet_alias(u8 *p, int back)
{
    for (int i=0;i<N_PETS;i++) {
        const u8 *a=pets[i];
        if (*p!=a[0]) continue;
        if (back ? !p[1] && rd16(p+2)==a[1] : p[1]==a[2] && rd16(p+2)==2) {
            p[1]=back ? a[2] : 0;
            wr16(p+2,back ? 2 : a[1]);
            return i;
        }
    }
    return -1;
}

static u32 picture(u32 t,u32 id)
{
    for (u32 i=0;i<N_PETS;i++) if (pets[i][0]==t && pets[i][3]==id) return pets[i][1];
    return 2;
}

static __attribute__((noinline)) int shared_save(u8 *u,u8 *b,int jp,struct crc *c)
{
    u32 sex=u[0x20]&1,n,k;
    u16 native[44];
    u8 used[44];
    zero((u8 *)native,sizeof native);
    zero(used,sizeof used);
    for (n=0;n<1500;n++) {
        u8 *p=u+C_BOX+28*n;
        if (!*p || raw_relic(p)) continue;
        int i=find_alias(p,jp,sex);
        if (i>=0) {
            wr16(b+EXTENT,n+1);
            if (shared_end(b)<4096+rd16(b+52)*6) return 0;
            project(p,i,hint(b,n),c);
            used[i]=1;
        } else for (k=0;k<N_GEAR;k++)
            if (*p==aliases[k].kind && rd16(p+2)==aliases[k].home) native[k]++;
    }
    for (n=0;n<600;n++) {
        u8 *p=u+C_CATS+4*n;
        int i=pet_alias(p,0);
        if (i>=0) {
            b[PETS+n]=i+1;
            used[34+i]=1;
        } else for (k=0;k<N_PETS;k++)
            if (*p==pets[k][0] && rd16(p+2)==pets[k][1] && !p[1]) native[34+k]++;
    }
    for (n=0;n<44;n++) if (used[n]) wr16(b+NATIVE+2*n,native[n]);
    for (n=0;n<7;n++) for (k=0;k<2;k++) {
        u8 *p=u+(k ? 0x12638 : 0x48)+28*n, temp[12];
        int i=find_alias(p,jp,sex);
        if (i<0) continue;
        copy(b+(k ? 0xc02 : 0xb30)+28*n,p,28);
        if (!k) wr16(b+0xbf4+2*n,rd16(u+0x10c+2*n));
        if (aliases[i].fit & (16u<<sex)) project(p,i,temp,c);
        else {
            zero(p+1,27);
            if (!k) wr16(u+0x10c+2*n,65535);
        }
    }
    for (n=0;n<51;n++) for (k=0;k<3;k++) {
        u8 *r=u+clean_record(n),*p=r+52+4*k;
        u32 index=rd16(r+64+2*k);
        int a=pet_alias(p,0);
        if (a>=0 && (index>=600 || b[PETS+index]!=a+1)) {
            /* Unbound card copies own no box stock. Restore only over that exact picture. */
            u8 *link=b+0x460+4*(3*n+k);
            wr16(link,index);
            link[2]=128+a;
            wr32(b+0xa64+4*n,fingerprint(c,r));
        }
    }
    return 1;
}

static __attribute__((noinline)) void shared_items(u8 *u,u8 *b)
{
    u32 m[8], n, i, count=0;
    zero((u8 *)m,sizeof m);
    for (n=0;n<1432;n++) {
        u8 *p=stack_at(u,n);
        if (!rd16(p)) continue;
        for (i=0;i<8;i++) if (rd16(p)==ticket_home(ticket(i))) m[i]+=rd16(p+2);
    }
    for (n=0;n<rd16(b+52);n++) {
        u8 *row=b+4096+6*n;
        u32 slot=rd16(row), id=rd16(row+2);
        if (slot<1432 && moved_item(id)) {
            u8 *p=stack_at(u,slot);
            u8 *v=b+TOTALS+8*(id==1873 ? 7 : id-1910);
            b[ITEM_MASK+slot/8] |= 1u<<(slot&7);
            wr32(v,m[id==1873 ? 7 : id-1910]);
            wr32(v+4,rd32(v+4)+rd16(row+4));
            wr16(p,ticket_home(id));
            wr16(p+2,rd16(row+4));
        } else {
            if (count<n) copy(b+4096+6*count,row,6);
            count++;
        }
        if (count<=n) zero(row,6);
    }
    wr16(b+52,count);
}

static __attribute__((noinline)) void refit(u8 *u,u8 *b,u8 *p,u8 *row,u32 old,u32 n,const struct alias *a,int changed)
{
    u32 space,k,home=rd16(p+2),level=p[1];
    wr16(p+2,a->imported);
    if (*p>=7) {
        if (!(p[19]&192)) p[19]|=row[1];
    } else {
        u32 max=(b[7]&1) ? a->u : a->g;
        if (p[1]>=grade(a) && row[1]>p[1]) p[1]=row[1];
        if (p[1]>max) p[1]=max;
    }
    space=trim(p+6,((b[7]&1) ? a->fit : a->fit>>2)&3,0,b);
    for (k=6;k<12;k+=2) {
        u32 gem=rd16(row+k), j=gem&32767;
        if (!j || j>=290) continue;
        if ((stones[j]>>12)<=space) {
            u32 v=changed ? 6 : k;
            if (rd16(p+v)) for (v=6;v<12 && rd16(p+v);v+=2) {}
            if (v<12) {
                wr16(p+v,gem);
                space-=stones[j]>>12;
                continue;
            }
        }
        owe(b,j,1);
    }
    for (k=0;k<7;k++) {
        u8 *dest=u+0x48+28*k,*idx=u+0x10c+2*k;
        if (*dest==*p && ((rd16(idx)==n && dest[1]==level && rd16(dest+2)==home) ||
            (rd16(b+0xbf4+2*k)==old && b[0xb30+28*k]==*p && rd16(idx)==65535 && !any(dest+1,27)))) {
            copy(dest,p,28);
            wr16(idx,n);
        }
    }
}

static void refit_pet(u8 *u,u8 *p,u32 index)
{
    u32 n,k;
    for (n=0;n<51;n++) {
        u8 *r=u+clean_record(n);
        for (k=0;k<3;k++) {
            u8 *wear=r+52+4*k;
            if (rd16(r+64+2*k)==index && same(wear,p,4)) pet_alias(wear,1);
        }
    }
    pet_alias(p,1);
}

static u32 merit(const u8 *p)
{
    return p[1]*4+!!rd16(p+6)+!!rd16(p+8)+!!rd16(p+10);
}

static int outside(const u8 *p,const struct alias *a)
{
    return *p>=7 ? p[19]&192 : p[1]>grade(a);
}

/* Only the best 'need' upgrades fit. If the current one is among them,
 * pair it with the lowest masked value, otherwise use the highest.
 * Never move a jewel or disturb an intact group. */
static __attribute__((noinline)) void distribute(u8 *base,u8 *b,u8 *row,u32 count,const u8 *current,u32 need,struct crc *c)
{
    u32 check=rd32(row+2), identical=0, higher=0, changed=0;
    u8 *best=row,*lowest=row;
    for (u32 j=0;j<count;j++) {
        u8 *r=hint(b,j);
        if (*r!=*row || rd32(r+2)!=check) continue;
        identical++;
        higher+=r[1]>current[1];
        if (r[1]>best[1]) best=r;
        if (r[1]<lowest[1]) lowest=r;
    }
    if (best==lowest) return;
    const struct alias *a=aliases+*row-1;
    for (u32 j=0;j<1500;j++) {
        u8 *p=base+j*28;
        if (*p!=a->kind || rd16(p+2)!=a->home || raw_relic(p)) continue;
        higher+=p[1]>current[1];
        if (crc_of(c,p,28)==check && identical) identical--;
        /* A native double cannot stand in for an upgrade in an import's own slot. */
        if (j<count && *hint(b,j)==*row && rd32(hint(b,j)+2)==check && outside(p,a)) changed=1;
    }
    if (!identical && !changed) return;
    if (outside(current,a) && (*current>=7 || higher<need)) best=lowest;
    u8 tmp=row[1];
    row[1]=best[1];
    best[1]=tmp;
}

/* Only a level increase or fresh honing may differ from the published bytes. */
static int upgraded_from(const u8 *p,u32 check,struct crc *c)
{
    u8 before[28];
    copy(before,p,28);
    if (*p>=7) {
        before[19]&=63;
        return crc_of(c,before,28)==check;
    }
    for (before[1]=0;before[1]<p[1];before[1]++)
        if (crc_of(c,before,28)==check) return 1;
    return 0;
}

/* Worn link, exact place, upgrade in place, moved intact, remaining quota.
 * Consumed hints are cleared only in the working copy. */
static __attribute__((noinline)) void recover_kind(u8 *u,u8 *b,struct crc *c,u32 i,struct hf_links *sets)
{
    int cat=i>=34;
    u32 id=cat ? i-33 : i+1, width=cat ? 4 : 28, limit=cat ? 600 : 1500;
    u32 count=cat ? 600 : rd16(b+EXTENT), k=0, total=0, n, j, phase;
    u32 m=rd16(b+NATIVE+2*i), upgraded=0;
    const struct alias *a=cat ? 0 : aliases+i;
    u32 t=cat ? pets[i-34][0] : a->kind, h=cat ? pets[i-34][1] : a->home;
    u8 *base=u+(cat ? C_CATS : C_BOX);
#define CLAIM(z) (cat ? b+PETS+(z) : hint(b,(z)))
    for (n=0;n<count;n++) if (*CLAIM(n)==id) k++;
    if (!k) return;
    for (n=0;n<limit;n++) {
        const u8 *p=base+n*width;
        if (*p!=t || rd16(p+2)!=h || (cat ? p[1] : raw_relic(p))) continue;
        total++;
        if (!cat && outside(p,a)) upgraded=1;
    }
    u32 need=total>m ? total-m : 0;
    if (need>k) need=k;
    u32 part=t>=7 ? 0 : t;
    for (phase=0;phase<5 && need;phase++) {
        if (cat && phase!=1 && phase!=4) continue;
        u32 first=phase ? 0 : rd16(u+0x10c+2*part);
        for (n=first;n<limit && need && (phase || n==first);n++) {
            u8 *p=base+n*width;
            if (*p!=t || rd16(p+2)!=h || (cat ? p[1] : raw_relic(p))) continue;
            u32 check=cat ? 0 : crc_of(c,p,28);
            if (phase<=2) {
                j=phase ? n : rd16(b+0xbf4+2*part);
                if (j>=count || *CLAIM(j)!=id) continue;
                if (!phase && (b[0xb30+28*part]!=t || !same(u+0x48+28*part,p,28))) continue;
                if (!cat && rd32(CLAIM(j)+2)!=check &&
                    (phase==1 || !upgraded_from(p,rd32(CLAIM(j)+2),c))) continue;
            } else for (j=0;j<count;j++) {
                u8 *r=CLAIM(j);
                if (*r==id && (phase==4 || rd32(r+2)==check)) break;
            }
            if (j>=count) continue;
            if (!cat && k>need) for (u32 z=0;z<count;z++)
                if (*hint(b,z)==id && rd32(hint(b,z)+2)==rd32(hint(b,j)+2) &&
                    merit(hint(b,z))>merit(hint(b,j))) j=z;
            if (cat) refit_pet(u,p,n);
            else {
                u8 *r=hint(b,j);
                if (sets) sets->dest[j]=n+1;
                if (upgraded && k>1) distribute(base,b,r,count,p,need,c);
                refit(u,b,p,r,j,n,a,check!=rd32(r+2));
            }
            *CLAIM(j)=0;
            k--;
            need--;
        }
    }
    if (!cat && k) for (n=0;n<count;n++) if (*hint(b,n)==id)
        for (j=6;j<12;j+=2) {
            u32 gem=rd16(hint(b,n)+j)&32767;
            if (gem && gem<290) owe(b,gem,1);
        }
#undef CLAIM
}

static __attribute__((noinline)) void recover_stack(u8 *u,u8 *b,u32 i)
{
    const u8 *v=b+TOTALS+8*i;
    u32 m=rd32(v), k=rd32(v+4), h=ticket_home(ticket(i)), total=0,n,pass;
    if (!k) return;
    for (n=0;n<1432;n++) {
        u8 *p=stack_at(u,n);
        if (rd16(p)==h) total+=rd16(p+2);
    }
    total=total>m ? total-m : 0;
    if (total>k) total=k;
    for (pass=0;pass<2;pass++) for (n=0;n<1432;n++) {
        u8 *p=stack_at(u,n);
        if (rd16(p)!=h || (!pass && !(b[ITEM_MASK+n/8]&(1u<<(n&7))))) continue;
        u32 amount=rd16(p+2);
        if (amount<=total) {
            wr16(p,ticket(i));
            total-=amount;
        } else if (total) {
            wr16(p+2,amount-total);
            owe(b,290+i,total);
            total=0;
        }
    }
}

static __attribute__((noinline)) u32 recover_shared(u8 *u,u8 *b,int full,struct crc *c,struct hf_links *sets)
{
    u32 i,n,left=0,sex=u[0x20]&1;
    if (full) {
        for (i=0;i<44;i++) recover_kind(u,b,c,i,sets);
        for (n=0;n<7;n++) {
            u8 *p=u+0x12638+28*n,*orig=b+0xc02+28*n,temp[28],row[12];
            int a=find_alias(orig,b[7]&1,sex);
            if (a<0) continue;
            copy(temp,orig,28);
            if (aliases[a].fit & (16u<<sex)) project(temp,a,row,c);
            else zero(temp+1,27);
            if (same(p,temp,28)) copy(p,orig,28);
        }
        for (n=0;n<51;n++) for (i=0;i<3;i++) {
            u8 *r=u+clean_record(n),*link=b+0x460+4*(3*n+i),*p=r+52+4*i;
            u32 a=link[2]-128u;
            if (a<10 && rd16(link)==rd16(r+64+2*i) && *p==pets[a][0] && rd16(p+2)==pets[a][1] &&
                fingerprint(c,r)==rd32(b+0xa64+4*n)) pet_alias(p,1);
        }
        for (i=0;i<8;i++) recover_stack(u,b,i);
    }
    for (i=1;i<298;i++) {
        u8 *v=b+HF_DEBT+2*i;
        u32 amount=rd16(v),key=i<290 ? stones[i]&4095 : ticket(i-290);
        if (!amount) continue;
        for (int pass=0;pass<2;pass++) for (n=0;n<clean_limit(u,2) && amount;n++) {
            u8 *p=stack_at(u,n);
            u32 count=rd16(p+2);
            if (rd16(p)!=(pass ? 0 : key) || count>=99) continue;
            u32 add=amount>99-count ? 99-count : amount;
            wr16(p,key);
            wr16(p+2,count+add);
            amount-=add;
        }
        wr16(v,amount);
        left+=amount;
    }
    return left;
}
