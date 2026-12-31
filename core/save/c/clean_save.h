/* HFXU v2/v3. Included by extras.c to share the v1 field table and CRC implementation.
 * All modifications, including reflagging a suffix, are to working copies only. */
#define C_BOX 0x1746
#define C_CATS 0xBB56
#define C_SIZE HF_EXTRAS_USER_IMAGE_SIZE
#define C_ID_JP 0x1274c

static u32 clean_at(u32 q)
{
    return !q ? C_BOX : q == 1 ? C_CATS : q == 2 ? 0x166 : q == 3 ? 0xcafc : 0xcb1c;
}

static u32 clean_limit(const u8 *u, u32 q)
{
    u32 a = u[0xf228], steps = ((a >> 6) & 1) + (a >> 7);
    return !q ? 1100 + steps*200 : q == 1 ? 200 + steps*200 : q == 2 ? 1200 + steps*100 : q == 3 ? 8 : 24;
}

static u32 clean_record(u32 n) { return n ? 0xf340 + (n-1)*232 : 0xc4b8; }

#include "shared.h"

static int coil(const u8 *p, int jp) { return !jp && *p==3 && rd16(p+2)==402; }

static int tagged(const u8 *p) { return p[0] < 3 && p[1] && rd16(p+2) == 2; }

static int cat_id(u32 type, u32 id, int jp)
{
    if (type == 2 && id >= 179 && id < 220) return 1;
    if (type == 1 && id >= 168 && id < 206) return 1;
    if (!type && id >= 174 && id < 215) return 1;
    if (jp) return type == 1 && (id == 160 || id == 163);
    if (type == 2)
        return id == 68 || id == 69 || id == 71 || id == 76 || id == 160 || id == 161 || id == 164 ||
               id == 167 || id == 171;
    if (type == 1)
        return id == 63 || id == 64 || id == 151 || id == 157 || id == 161 || id == 163;
    return id == 63 || id == 64 || id == 65 || id == 71 || id == 156 || id == 157 || id == 158 ||
           id == 161 || id == 164;
}

static void mark_bit(u8 *p, u32 stride, u32 bit, u8 *stored, int back)
{
    u32 n, mask = 1u << (bit & 7);
    for (n = 0, p += bit >> 3; n < 3; n++, p += stride)
        if (back) {
            if (*stored & (1u << n)) *p |= mask;
        } else if (*p & mask) {
            *stored |= 1u << n;
            *p &= ~mask;
        }
}

static void details(u8 *u, u8 *b, int jp, int back)
{
    u32 n, i;
    u8 *flags = b + 0xce0;
#define G(bit) mark_bit(u+0xce1c, 1108, bit, flags++, back)
#define F(bit) mark_bit(u+0xdb18, 75, bit, flags++, back)
    G(414); G(415); G(420); G(421);
    if (!jp) { G(970); G(971); }
    G(1448); G(1449); G(1898); G(1899);
    if (!jp) { G(1994); G(1995); G(2472); }
    G(3530); G(3531); G(3986); G(3987);
    if (!jp) { G(4082); G(4083); }
    G(4588); G(4590); G(5040); G(5041);
    if (!jp) { G(5046); G(5047); }
    G(7087); G(8605); G(5192); G(5193); G(5194); G(5195); G(5197);
    if (jp) { F(360); F(363); }
    else {
        F(63); F(64); F(65); F(71); F(156); F(157); F(158); F(161); F(164); F(263); F(264);
        F(351); F(357); F(361); F(363); F(468); F(469); F(471); F(476); F(560); F(561); F(564); F(567); F(571);
    }
#undef G
#undef F
    for (n = 0; n < 5; n++) {
        u8 *p = u + 0x12608 - 72*jp + (!n ? 0x10c2 : n == 1 ? 0x1107 : n == 2 ? 0x1106 : n == 3 ? 0x1151 : 0x1150);
        if (back) {
            u32 saved=b[0xcc6+n];
            if (saved && *p==(b[4]<3 ? 2 : picture(!n ? 2 : 1-(n&1),saved))) *p=saved;
        } else if (cat_id(!n ? 2 : 1-(n&1), *p, jp)) {
            b[0xcc6+n] = *p;
            *p = picture(!n ? 2 : 1-(n&1),*p);
        }
    }
    for (i = 0; i < 12; i += 2) {
        u8 *p = u+0xec3e + i;
        if (back) {
            u32 id=rd16(b+0xcd0+i);
            if (moved_item(id) && rd16(p)==(b[4]<3 ? 0 : ticket_home(id))) wr16(p,id);
        } else if (moved_item(rd16(p))) {
            wr16(b+0xcd0+i,rd16(p));
            wr16(p,ticket_home(rd16(p)));
        }
    }
}

static void hide_wear(u8 *u, u8 *b, int jp, struct crc *c)
{
    u32 n,k;
    for (n=0;n<7;n++) for (k=0;k<2;k++) {
        u8 *p=u+(k ? 0x12638 : 0x48)+28*n;
        if (!coil(p,jp)) continue;
        if (!k) {
            wr16(b+0xbf4+2*n,rd16(u+0x10c+2*n));
            wr16(u+0x10c+2*n,65535);
        }
        copy(b+(k ? 0xc02 : 0xb30)+28*n,p,28);
        zero(p+1,27);
    }
    for (n = 0; n < 51; n++)
        for (k = 0; k < 3; k++) {
            u8 *r = u+clean_record(n), *p = r+52+4*k, *link = b+0x460+4*(3*n+k);
            u32 index = rd16(r+64+2*k);
            if (!tagged(p)) continue;
            /* An unbound worn copy already has the safe inline representation. */
            if (index >= 600 || !same(p,u+C_CATS+4*index,4)) continue;
            wr32(b+0xa64+4*n,fingerprint(c,r));
            wr16(link,index);
            copy(link+2,p,2);
            p[1] = 0;
            wr16(r+64+2*k,65535);
        }
    details(u,b,jp,0);
}

/* Place fields can repeat among waiters. Only the active prefix can have links. */
static void restore_wear(u8 *u, const u8 *b, u32 q, u32 old, u32 dest, struct crc *c)
{
    u32 n, k;
    if (q == 0) {
        for (n = 0; n < 7; n++) {
            const u8 *orig = b+0xb30+28*n;
            u8 *p = u+0x48+28*n;
            u32 idx = rd16(u+0x10c+2*n);
            if (!*orig || rd16(b+0xbf4+2*n) != old) continue;
            if (*orig >= 7) {
                if (!same(p,b+0xd20,28) || idx >= 1500 || !same(u+C_BOX+28*idx,p,28)) continue;
            } else if (idx != 65535 || *p != *orig || any(p+1,27)) continue;
            copy(p,orig,28);
            wr16(u+0x10c+2*n,dest);
        }
    } else {
        for (n = 0; n < 51; n++)
            for (k = 0; k < 3; k++) {
                const u8 *link = b+0x460+4*(3*n+k);
                u8 *r = u+clean_record(n), *p = r+52+4*k;
                if (link[3] && rd16(link) == old && rd16(r+64+2*k) == 65535 &&
                    *p == link[2] && !p[1] && rd16(p+2) == 2 && same(u+C_CATS+4*dest,link+2,2) &&
                    fingerprint(c,r) == rd32(b+0xa64+4*n)) {
                    p[1] = link[3];
                    wr16(r+64+2*k,dest);
                }
            }
    }
}

static u32 row_pos(const u8 *b, u32 q, u32 i)
{
    u32 end=shared_end(b);
    return q == 0 ? end-30*(i+1) : end-30*rd16(b+0x444)-4*(i+1);
}

static u32 item_queue(u32 place) { return place < 1400 ? 2 : place < 1408 ? 3 : 4; }

void hf_clean_mark(u8 *m, u32 mode, const u8 *identity, u32 slot, u32 jp, const u8 *bank)
{
    wr32(m,0x32534648u);
    m[4] = mode;
    m[5] = slot | (jp << 7);
    if (bank) {
        wr32(m+16,rd32(bank+8));
        wr32(m+20,rd32(bank+60));
    }
    wr32(m+24,crc32(m,24)^crc32(identity,8));
}

int hf_clean_mode(const u8 *m, const u8 *identity, u32 slot)
{
    if (!identity || !m || rd32(m) != 0x32534648u || (m[5]&127) != slot || m[4]<1 || m[4]>4 ||
        rd32(m+24) != (crc32(m,24)^crc32(identity,8))) return 0;
    return m[4];
}

int hf_clean_matches(const u8 *m, const u8 *b, const u8 *id, u32 slot)
{
    return b && hf_extras_owned_by(b,id,slot) && rd32(b+8) == rd32(m+16) && rd32(b+60) == rd32(m+20) &&
           (!(b[7]&128) || b[7] == 128+(m[5]>>7));
}

/* A published v2 weapon may still be waiting for room. */
static u32 set_at(u32 n) { return n<40 ? n*86 : 0x1c10+(n-40)*36; }
static u32 set_size(u32 n) { return n<40 ? 86 : 36; }
static u32 link_at(const u8 *b) { return 4096+rd16(b+52)*6; }

/* Retail has no usable set record for these shared IDs. The pieces themselves
 * stay in the box. Keep the table in sync with pieces_for (test_clean_save). */
static int blank_ref(const u8 *p, int jp)
{
    static const u16 ids[] = {
        1*1024+406, 1*1024+407, 1*1024+408, 1*1024+409, 1*1024+412, 1*1024+413, 1*1024+418,
        1*1024+419, 1*1024+424, 1*1024+425, 1*1024+426, 1*1024+427,
        2*1024+404, 2*1024+405, 2*1024+406, 2*1024+407,
        3*1024+390, 3*1024+391, 3*1024+396, 3*1024+397, 3*1024+398, 3*1024+399, 3*1024+400,
        3*1024+401, 3*1024+410, 3*1024+411, 3*1024+849, 3*1024+850, 3*1024+851, 3*1024+852, 3*1024+853,
        4*1024+404, 4*1024+405, 4*1024+406, 4*1024+407, 4*1024+408, 4*1024+409, 4*1024+416,
        4*1024+417, 4*1024+418, 4*1024+419,
        5*1024+404, 5*1024+411, 5*1024+412, 5*1024+413, 5*1024+414, 5*1024+422, 5*1024+423,
        7*1024+107, 7*1024+108, 7*1024+109, 7*1024+110, 7*1024+111, 7*1024+112, 7*1024+113, 7*1024+227,
        8*1024+107, 8*1024+231, 8*1024+233,
        9*1024+112, 9*1024+113, 9*1024+114, 9*1024+115,
        10*1024+91, 10*1024+92,
        13*1024+86, 13*1024+87, 13*1024+88, 13*1024+89, 13*1024+90,
        14*1024+81, 14*1024+82, 14*1024+83, 14*1024+84,
        15*1024+96, 15*1024+97, 15*1024+98, 15*1024+99,
        16*1024+83, 16*1024+84,
        17*1024+104, 17*1024+105, 17*1024+108, 17*1024+109, 17*1024+213,
        18*1024+78, 18*1024+79,
        19*1024+38, 19*1024+134,
        20*1024+35, 20*1024+36, 20*1024+100,
    };
    u32 t=*p, id=rd16(p+2);
    if (jp) return t==18 && id==170;
    if (id<1024)
        for (u32 i=0;i<sizeof ids/sizeof *ids;i++)
            if (t*1024+id==ids[i]) return 1;
    return 0;
}

/* A direct link names a retained box slot. Reusing the slot for a different
 * kind or ID invalidates the set, even if retail already cleared the link. */
static u32 moved_to(const struct hf_links *links,u32 old)
{
    return links && links->dest[old] ? links->dest[old]-1u : old;
}

static u32 box_crc(struct crc *c, const u8 *u, const u8 *p, const u8 *end,
                   const struct hf_links *links, int jp)
{
    u32 keys[6], used=0;
    for (;p<end;p+=10) {
        u32 slot=rd16(p+2);
        if (!(slot&HF_SET_DIRECT)) continue;
        u32 old=slot&2047;
        const u8 *r=u+C_BOX+moved_to(links,old)*28;
        u32 piece=rd16(r+2);
        if (links && (slot&0x3800)) {
            int id=find_alias(r,jp,u[0x20]&1);
            if (id<0 || !links->dest[old]) return 0;
            piece=aliases[id].home;
        }
        keys[used++]=(*r<<16)|piece;
        if (used==6) break;
    }
    return used ? crc_of(c,(const u8 *)keys,used*4) : 0;
}

static int matches_set(const u8 *hashes, u32 n, u32 crc)
{
    return crc==rd32(hashes+4*n) || (crc && crc==rd32(hashes+256+4*n));
}

static void set_part(u8 *record, u32 part, u32 weapon, const u8 *restore)
{
    u32 k=part&7;
    wr16(record+2*k,restore ? rd16(restore+2)&2047 : part<320 && !k ? weapon : 65535);
    if (part<320) {
        if (restore) copy(record+42+6*k,restore+4,6);
        else zero(record+42+6*k,6);
    }
}

/* Keep retained armour visible to a compatible game. A blank weapon
 * must have no decorations or retail erases the entire set. */
static void mask_link(u8 *record, const u8 *p, u32 weapon)
{
    u32 part=rd16(p);
    if (!(rd16(p+2)&HF_SET_DIRECT)) set_part(record,part,weapon,0);
    else {
        u32 space=(rd16(p+2)>>11)&7;
        if (space) trim(record+42+6*(part&7),space-1,0,0);
        else if (!(part&7)) zero(record+42,6);
    }
}

static const u8 *group_end(const u8 *p, const u8 *end)
{
    u32 n=rd16(p)>>3;
    do p+=10; while (p<end && rd16(p)>>3==n);
    return p;
}

/* Test the common record on copies. Move a masked field with its owner,
 * but keep an ordinary retail level increase at the slot that earned it. */
static int projected(u8 *p, const u8 *u, u32 slot, int jp, struct crc *c)
{
    u8 scratch[12];
    copy(p,u+C_BOX+28*slot,28);
    int id=find_alias(p,jp,u[0x20]&1);
    if (id>=0) project(p,id,scratch,c);
    return id;
}

static int locked(const u8 *bits,u32 n) { return bits[n>>3]&(1u<<(n&7)); }

static int twins(u8 *u,u32 left,u32 right,const struct hf_links *links,struct crc *c,int apply)
{
    u8 a[28],b[28],*x=u+C_BOX+28*left,*y=u+C_BOX+28*right;
    if (*x!=*y || !*x || raw_relic(x) || raw_relic(y)) return 0;
    int i=projected(a,u,left,links->japan,c), j=projected(b,u,right,links->japan,c);
    u32 field=0;
    if (*x>=7) {
        if (locked(links->honed,left) || locked(links->honed,right)) field=19;
        a[19]&=63;
        b[19]&=63;
    } else if (a[1]!=b[1]) {
        if (a[1]!=x[1] || b[1]!=y[1] || (i>=0 && b[1]>grade(aliases+i)) ||
            (j>=0 && a[1]>grade(aliases+j))) return 0;
        field=1;
        a[1]=b[1];
    }
    if (!same(a,b,28)) return 0;
    if (apply) {
        copy(a,x,28);
        copy(b,y,28);
        if (field) { a[field]=y[field]; b[field]=x[field]; }
        for (u32 k=0;k<7;k++) {
            u32 n=rd16(u+0x10c+2*k);
            u8 *p=u+0x48+28*k;
            if (n==left && same(p,x,28)) copy(p,b,28);
            if (n==right && same(p,y,28)) copy(p,a,28);
        }
        copy(x,b,28);
        copy(y,a,28);
    }
    return 1;
}

static u32 origin(const struct hf_links *links,u32 slot)
{
    for (u32 i=0;i<1500;i++) if (links->dest[i]==slot+1) return i;
    return 1500;
}

/* The selected hunter is now live. Reconstruct the outgoing set in private,
 * then commit its permutation only after the entire fingerprint matches. */
static __attribute__((noinline)) int settle(u8 *u,const u8 *r,struct hf_links *links,struct crc *c,
                                            u32 n,const u8 *start,const u8 *end,u8 *fixed)
{
    u8 check[86];
    int jp=links->japan;
    copy(check,r,86);
    u16 target[7];
    u32 k, linked=0;
    for (k=0;k<7;k++) {
        u32 slot=rd16(r+2*k);
        target[k]=1500;
        if (slot>=1500) continue;
        u32 old=origin(links,slot);
        if (old<1500) wr16(check+2*k,old);
    }
    for (const u8 *p=start;p<end;p+=10) {
        k=rd16(p)&7;
        linked|=1u<<k;
        if (!(rd16(p+2)&HF_SET_DIRECT)) continue;
        if (rd16(r+2*k)<1500) {
            wr16(check+2*k,rd16(p+2)&2047);
            /* A whole retry may have the restored jewels or the published ones. */
            if (same(check+42+6*k,p+4,6)) mask_link(check,p,0);
        } else if (k && rd16(r+2*k)==65535 && !any(check+42+6*k,6)) {
            set_part(check,k,0,p);
            mask_link(check,p,0);
        }
    }
    if (!matches_set(links->hashes,n,crc_of(c,check,86))) {
        /* A set can have several ordinary pairs. Check combinations only
         * after the first guess failed. Bound the work on a damaged card. */
        u16 options[280],start_at[8];
        start_at[0]=0;
        u32 count=0;
        for (k=0;k<7;k++) {
            u32 slot=rd16(r+2*k);
            if (slot<1500 && !(linked&(1u<<k))) {
                u8 tmp[28];
                projected(tmp,u,slot,jp,c);
                u32 sum=crc_of(c,tmp,28);
                for (u32 h=0;h<links->keys && count<280;h++) {
                    const u8 *key=links->sort[h];
                    if (sum==rd32(key+2) || (k<6 && upgraded_from(tmp,rd32(key+2),c)))
                        options[count++]=rd16(key);
                }
            }
            start_at[k+1]=count;
        }
        u16 cursor[7];
        copy((u8 *)cursor,(const u8 *)start_at,sizeof cursor);
        for (u32 trial=0;trial<4096;trial++) {
            for (k=0;k<7;k++)
                if (start_at[k]!=start_at[k+1]) wr16(check+2*k,options[cursor[k]]);
            if (matches_set(links->hashes,n,crc_of(c,check,86))) goto matched;
            for (k=0;k<7;k++) {
                if (++cursor[k]<start_at[k+1]) break;
                cursor[k]=start_at[k];
            }
            if (k==7) break;
        }
        return 0;
    }
matched:
    for (k=0;k<7;k++) {
        u32 slot=rd16(r+2*k),old=rd16(check+2*k);
        if (slot>=1500) continue;
        u32 was=origin(links,slot);
        if (old==was || (old==slot && was==1500 && !links->dest[old])) continue;
        u32 dest=links->dest[old]-1u;
        if (dest>=1500) {
            if (linked&(1u<<k)) break;
            if (was==1500) dest=slot;
            else for (dest=0;dest<1500;dest++)
                if (!locked(fixed,dest) && twins(u,slot,dest,links,c,0) && origin(links,dest)==1500) break;
        }
        if (dest>=1500 || locked(fixed,slot) || locked(fixed,dest) || !twins(u,slot,dest,links,c,0)) break;
        target[k]=dest;
    }
    if (k<7) return 0;
    for (k=0;k<7;k++) {
        u32 slot=rd16(r+2*k),dest=target[k];
        if (slot>=1500) continue;
        fixed[slot>>3]|=1u<<(slot&7);
        if (dest>=1500) continue;
        u32 other=origin(links,slot);
        if (slot!=dest) twins(u,slot,dest,links,c,1);
        if (other<1500) links->dest[other]=dest+1;
        links->dest[rd16(check+2*k)]=slot+1;
    }
    return 1;
}

void hf_clean_links(u8 *sets, struct hf_links *links, u8 *user)
{
    struct crc c;
    u8 fixed[188];
    const u8 *p=(const u8 *)links->rows, *end=p+10*links->count, *next;
    if (user) {
        crc_table(&c);
        zero(fixed,sizeof fixed);
    }
    for (u32 n=0;n<64;n++,p=next) {
        next=p<end && rd16(p)/8==n ? group_end(p,end) : p;
        u8 *record=sets+set_at(n);
        if (user) {
            if (n<40) {
                if (p==next && !rd32(links->hashes+4*n)) continue;
                if (!settle(user,record,links,&c,n,p,next,fixed)) continue;
            } else if (p==next || !matches_set(links->hashes,n,crc_of(&c,record,set_size(n)))) continue;
        }
        for (const u8 *a=p;a<next;a+=10) {
            if (!user) mask_link(record,a,links->weapon);
            else if (rd16(a+2)&(32768|HF_SET_DIRECT)) {
                set_part(record,rd16(a),0,a);
                if (rd16(a+2)&HF_SET_DIRECT)
                    wr16(record+2*(rd16(a)&7),moved_to(links,rd16(a+2)&2047));
            }
        }
    }
}

/* A link follows a queue ordinal. Project live links back onto a single
 * record before checking whether its unplaced suffix still belongs to it. */
static __attribute__((noinline)) int save_links(const u8 *sets, u8 *b, const u8 *carry, struct hf_links *links,
                      const u8 *previous, struct crc *c, const u8 *u)
{
    u32 n,i,k, start=link_at(b), stop=shared_end(b)-rd16(b+0x444)*30-rd16(b+0x446)*4;
    u32 count=0, next=start, weapon=rd16(b+0x44e);
    u8 record[86];
    const u8 *prior=0,*limit=0;
    if (previous && (previous[7]&128)) {
        prior=previous+link_at(previous);
        limit=prior+10*rd16(previous+0x44c);
    }
    u32 ceiling=stop;
    zero((u8 *)links->dest,sizeof links->dest);
    if (stop>start+sizeof links->rows) stop=start+sizeof links->rows;
    if (carry && !(carry[7]&128)) carry=0;
    for (n=0;n<64;n++) {
        u32 q=n>=40, active=rd16(b+0x448+2*q), first=next, live=0, native=0;
        copy(record,sets+set_at(n),set_size(n));
        if (!any(record,set_size(n))) continue;
        for (k=0;k<(q ? 3u : 6u);k++) {
            u32 old=rd16(record+2*k), part=8*n+k;
            if (old >= (q ? 600u : 1500u)) continue;
            i=0;
            while (i<active && rd16(b+row_pos(b,q,i))<old) i++;
            if (i==active || rd16(b+row_pos(b,q,i))!=old) {
                if (q) continue;
                const u8 *r=u+C_BOX+28*old;
                if (k ? *r!=k : *r<7 || *r>20 || raw_relic(r)) continue;
                u32 id=old<rd16(b+EXTENT) ? *hint(b,old) : 0;
                if (!id && ((!k && !any(record+42,6)) || !blank_ref(r,b[7]&1))) {
                    for (u32 z=0;z<N_GEAR;z++)
                        if (aliases[z].kind==*r && aliases[z].home==rd16(r+2) && rd16(b+NATIVE+2*z)) native=1;
                    continue;
                }
                i=HF_SET_DIRECT+old;
                if (id) i|=(sockets(aliases+id-1)+1)<<11;
            } else if (!q && k!=3) continue; /* Only waists enter the live hunter queue. */
            if (next+10>stop) return 0;
            live |= 1u<<k;
            wr16(b+next,part);
            wr16(b+next+2,i);
            if (!q) copy(b+next+4,record+42+6*k,6);
            mask_link(record,b+next,carry ? rd16(carry+0x44e) : weapon);
            count++;
            next+=10;
        }
        if (carry && matches_set(carry+HF_SET_CRC,n,crc_of(c,record,set_size(n)))) {
            u32 used=rd16(carry+0x448+2*q);
            for (i=0;i<rd16(carry+0x44c);i++) {
                const u8 *p=carry+link_at(carry)+10*i;
                if (rd16(p)/8!=n || (rd16(p+2)&HF_SET_DIRECT) || rd16(p+2)<used || (live & (1u<<(rd16(p)&7)))) continue;
                if (next+10>stop) return 0;
                if (!q && !(rd16(p)&7)) {
                    /* v2 may still have a weapon waiting behind a full box. */
                    for (weapon=0;weapon<1500;weapon++) {
                        const u8 *r=u+C_BOX+28*weapon;
                        if (*r>=7 && *r<=20 && !raw_relic(r)) break;
                    }
                    if (weapon==1500) return 0;
                    wr16(b+0x44e,weapon);
                }
                copy(b+next,p,10);
                wr16(b+next+2,active+rd16(p+2)-used);
                count++;
                next+=10;
            }
        }
        if (first==next && !native) continue;
        if (carry)
            for (i=first;i<next;i+=10) mask_link(record,b+i,weapon);
        wr32(b+HF_SET_CRC+4*n,crc_of(c,record,set_size(n)));
        if (!q) {
            wr32(b+HF_SET_BOX_CRC+4*n,box_crc(c,u,b+first,b+next,0,0));
            for (i=0;i<7;i++) {
                u32 slot=rd16(record+2*i);
                if (slot<1500 && u[C_BOX+28*slot] && !(slot<rd16(b+EXTENT) && *hint(b,slot)))
                    links->dest[slot]=1;
            }
        }
        /* A cut may leave an older substitute, never a licence to swap sets. */
        while (prior!=limit && rd16(prior)/8<n) prior+=10;
        if (prior!=limit && rd16(prior)/8==n && (u32)(group_end(prior,limit)-prior)==next-first &&
            same(prior,b+first,next-first))
            copy(b+HF_SET_CRC+256+4*n,previous+HF_SET_CRC+4*n,4);
    }
    links->count=count;
    links->weapon=weapon;
    copy((u8 *)links->rows,b+start,next-start);
    /* Sort keys for non-alias members use only space left after stock and links. */
    u32 keys=0;
    for (i=0;i<1500 && next+6<=ceiling;i++) if (links->dest[i]) {
        wr16(b+next,i);
        wr32(b+next+2,crc_of(c,u+C_BOX+28*i,28));
        next+=6;
        keys++;
    }
    wr16(b+HF_SORT_COUNT,keys);
    wr16(b+0x44c,links->count);
    if (!links->count) wr16(b+0x44e,0);
    return 1;
}

int hf_clean_split(u8 *u, u32 slot, const u8 *carry, u8 *b, u32 gen, u32 id_at,
                   const u8 *sets, struct hf_links *links, const u8 *previous)
{
    struct crc c;
    u32 q, i, count, jp = id_at == C_ID_JP, bottom;
    int items;
    items = hf_extras_split_user_at(u, HF_EXTRAS_USER_SIZE,slot,carry,C_SIZE,b,C_SIZE,gen,id_at);
    if (items < 0) return items;
    crc_table(&c);
    copy(b+0xd40,u+HF_SELECTOR,28);
    zero(u+HF_SELECTOR,28);
    b[4] = 3;
    b[7] = 128+jp;
    shared_items(u,b);
    items=rd16(b+52);
    bottom=4096+items*6;
    if (carry && carry[4]==3) copy(b+HF_DEBT,carry+HF_DEBT,HF_DEBT_SIZE);
    if (!shared_save(u,b,jp,&c)) return HF_EXTRAS_E_FULL;
    hide_wear(u,b,jp,&c);
    for (q = 0; q < 2; q++) {
        u32 width = q ? 4 : 28;
        count = 0;
        for (i = 0; i < (q ? 600u : 1500u); i++) {
            u8 *p = u+clean_at(q)+i*width, *row;
            if (!(q ? tagged(p) : coil(p,jp))) continue;
            if (row_pos(b,q,count) > C_SIZE || row_pos(b,q,count) < bottom) return HF_EXTRAS_E_FULL;
            row = b+row_pos(b,q,count++);
            wr16(row,i);
            copy(row+2,p,q ? 2 : 28);
            zero(p,width);
            if (q) *p = 255;
        }
        wr16(b+0x448+2*q,count);
        if (carry && (carry[7]&128))
            for (i = rd16(carry+0x448+2*q); i < rd16(carry+0x444+2*q); i++) {
                if (row_pos(b,q,count) > C_SIZE || row_pos(b,q,count) < bottom) return HF_EXTRAS_E_FULL;
                copy(b+row_pos(b,q,count++),carry+row_pos(carry,q,i),q ? 4 : 30);
            }
        wr16(b+0x444+2*q,count);
    }
    if (sets && links) {
        if (!save_links(sets,b,carry,links,previous,&c,u)) return HF_EXTRAS_E_FULL;
    } else wr16(b+0x44e,0);
    wr32(b+12,crc_of(&c,u+8,HF_EXTRAS_USER_SIZE-8));
    wr32(b+60,image_crc(&c,b,C_SIZE));
    hf_clean_mark(u+HF_SELECTOR,1,u+id_at,slot,jp,b);
    return items;
}

/* Make the consumed prefix of each queue explicit in a private copy for the v1 item writer. */
void hf_clean_suffix(u8 *b, const u8 *m)
{
    u32 i, k, seen[5], left = 0;
    struct crc c;
    for (k = 0; k < 5; k++) seen[k] = 0;
    if (b[7]&128) for (k = 0; k < 2; k++) wr16(b+0x448+2*k,rd16(m+6+2*k));
    for (i = 0; i < rd16(b+52); i++) {
        u8 *row = b+4096+6*i;
        u32 place = rd16(row)&32767;
        if (!(b[7]&128) && m[6] && !(rd16(row)&32768)) continue;
        k = item_queue(place);
        if (seen[k]++ >= rd16(m+6+2*k)) { place |= 32768; left++; }
        wr16(row,place);
    }
    wr16(b+54,left);
    crc_table(&c);
    wr32(b+60,image_crc(&c,b,C_SIZE));
}

/* A new publication carries live rows first, then the previous suffix. */
void hf_clean_balance(u8 *m, const u8 *b, const u8 *id, u32 slot)
{
    u32 q,i;
    zero(m,28);
    if (rd16(b+54) || rd32(b+0x444)!=rd32(b+0x448) || (b[4]==3 && any(b+HF_DEBT,HF_DEBT_SIZE))) {
        copy(m+6,b+0x448,4);
        for (i=0;i<rd16(b+52)-rd16(b+54);i++) {
            q=item_queue(rd16(b+4096+6*i));
            wr16(m+6+2*q,rd16(m+6+2*q)+1);
        }
        hf_clean_mark(m,2,id,slot,b[7]&1,b);
    } else hf_clean_mark(m,3,id,slot,b[7]&1,0);
}

static int vacant(const u8 *p, u32 q)
{
    return q == 0 ? !*p : q == 1 ? *p == 255 : !rd32(p);
}

static __attribute__((noinline)) u32 place_prefix(u8 *u, u8 *b, u32 q, u8 *m, int links, struct crc *c, struct hf_links *sets)
{
    u32 i, pass, n, limit = clean_limit(u,q), width = q ? 4 : 28, size = q < 2 ? rd16(b+0x444+2*q) : rd16(b+52);
    u32 used = rd16(m+6+2*q), end = used, next = 0, first = q < 3 ? 0 : q == 3 ? 1400 : 1408;
    u8 *base = u+clean_at(q);
    u8 reserved[188];
    zero(reserved,sizeof reserved);
    for (i = 0; i < limit; i++)
        end += vacant(base+i*width,q);
    for (pass = 0; pass < 2; pass++) {
        n = 0;
        for (i = 0; i < size; i++) {
            u8 *row = b+(q < 2 ? row_pos(b,q,i) : 4096+6*i), *to;
            u32 old = rd16(row)&32767, dest;
            if (q >= 2 && item_queue(old) != q) continue;
            if (!(b[7]&128) && m[6] && !(rd16(row)&32768)) continue;
            if (n++ < used || n > end) continue;
            old -= first;
            if (!pass) {
                if (old < limit && vacant(base+width*old,q)) reserved[old>>3] |= 1u<<(old&7);
                continue;
            }
            if (old < limit && vacant(base+width*old,q)) dest = old;
            else {
                while (next < limit && (!vacant(base+width*next,q) || (reserved[next>>3]&(1u<<(next&7))))) next++;
                if (next == limit) break;
                dest = next++;
            }
            to = base+dest*width;
            copy(to,row+2,q == 1 ? 2 : width);
            if (q == 1) wr16(to+2,2);
            if (q<2 && sets)
                for (u32 k=0;k<sets->count;k++) {
                    u8 *link=sets->rows[k];
                    if ((rd16(link)>=320)==q && rd16(link+2)==i) wr16(link+2,32768|dest);
                }
            if (links && q < 2 && i < rd16(b+0x448+2*q)) restore_wear(u,b,q,old,dest,c);
        }
    }
    wr16(m+6+2*q,end < n ? end : n);
    return n > end ? n-end : 0;
}

/* Alias landings are already known. Reserve exact positions before matching
 * the other members of the same sets, in old-slot then new-slot order. */
static __attribute__((noinline)) void follow_sort(struct hf_links *sets,const u8 *u,const u8 *keys,u32 count,struct crc *c)
{
    u8 used[188];
    zero(used,sizeof used);
    for (u32 i=0;i<1500;i++) if (sets->dest[i]) {
        u32 n=sets->dest[i]-1;
        used[n>>3]|=1u<<(n&7);
    }
    u32 pending=0;
    for (u32 k=0;k<count;k++) {
        const u8 *key=keys+6*k;
        u32 old=rd16(key);
        /* Writers emit increasing ordinary slots. An invalid key cannot take an alias. */
        if (old>=1500 || sets->dest[old] || (sets->keys && old<=rd16(sets->sort[sets->keys-1]))) continue;
        copy(sets->sort[sets->keys++],key,6);
        const u8 *r=u+C_BOX+28*old;
        if (*r && !raw_relic(r) && !(used[old>>3]&(1u<<(old&7))) && crc_of(c,r,28)==rd32(key+2)) {
            used[old>>3]|=1u<<(old&7);
            sets->dest[old]=old+1;
        } else pending++;
    }
    for (u32 n=0;n<1500 && pending;n++) {
        const u8 *r=u+C_BOX+28*n;
        if (!*r || raw_relic(r) || (used[n>>3]&(1u<<(n&7)))) continue;
        u32 crc=crc_of(c,r,28);
        for (u32 j=0;j<sets->keys;j++) {
            const u8 *key=sets->sort[j];
            u32 old=rd16(key);
            if (sets->dest[old] || crc!=rd32(key+2)) continue;
            sets->dest[old]=n+1;
            pending--;
            break;
        }
    }
}

static int clean_join(u8 *u, u8 *b, const u8 *id, u32 slot, struct crc *c, u8 *balance, struct hf_links *sets)
{
    u32 q, row, left = 0;
    int mode;
    u8 *m = u+HF_SELECTOR;
    struct field f;
    mode = hf_clean_mode(m,id,slot);
    if ((mode != 1 && mode != 2) || (!(b[7]&128) && mode!=2) ||
        !hf_clean_matches(m,b,id,slot)) return HF_EXTRAS_NONE;
    if (sets) {
        zero((u8 *)sets->dest,sizeof sets->dest);
        zero(sets->honed,sizeof sets->honed);
        for (u32 n=0;n<1500;n++)
            if (u[C_BOX+28*n+19]&192) sets->honed[n>>3]|=1u<<(n&7);
    }
    copy(balance,m,28);
    if (b[7]&128) copy(m,b+0xd40,28);
    else zero(m,28);
    if (b[4]==3) left+=recover_shared(u,b,mode==1,c,sets);
    if (sets && (b[7]&128)) {
        const u8 *p=b+link_at(b), *end=p+10*rd16(b+0x44c), *next;
        u8 *out=(u8 *)sets->rows;
        sets->weapon=rd16(b+0x44e);
        copy(sets->hashes,b+HF_SET_CRC,sizeof sets->hashes);
        sets->count=0;
        sets->japan=b[7]&1;
        sets->keys=0;
        if (b[4]==3) {
            /* In a whole save the aliases have already returned. Reserve their slots again. */
            if (mode==2) for (u32 i=0;i<rd16(b+EXTENT);i++)
                if (*hint(b,i)) sets->dest[i]=i+1;
            u32 count=rd16(b+HF_SORT_COUNT);
            follow_sort(sets,u,end,count>280 ? 280 : count,c);
        }
        for (;p<end;p=next) {
            u32 n=rd16(p)>>3;
            next=group_end(p,end);
            if (n<40 && box_crc(c,u,p,next,sets,b[7]&1)!=rd32(b+HF_SET_BOX_CRC+4*n)) {
                wr32(sets->hashes+4*n,0);
                continue;
            }
            for (;p<next;p+=10,out+=10) {
                copy(out,p,10);
                sets->count++;
            }
        }
    }
    if (mode == 1) {
        for (row = 0; field_get(row,&f); row++)
            if (f.file == HF_EXTRAS_USER) field_join(u,b,&f,c,0,1);
        join_cats(u,b,c);
        details(u,b,b[7]&1,1);
        for (row = 0; row < 7; row++) {
            u8 *p = u+0x12638+28*row, *orig = b+0xc02+28*row;
            if (b[4]==3 && !coil(orig,b[7]&1)) continue;
            if (*orig >= 7 ? same(p,b+0xd20,28) : *orig && *p == *orig && !any(p+1,27))
                copy(p,orig,28);
        }
    }
    for (q = b[7]&128 ? 0 : 2; q < 5; q++) left += place_prefix(u,b,q,balance,mode == 1,c,sets);
    if (left) hf_clean_mark(balance,2,id,slot,balance[5]>>7,b);
    else {
        zero(balance,28);
        hf_clean_mark(balance,3,id,slot,id==u+C_ID_JP,0);
    }
    return left;
}

int hf_clean_load(u8 *u, u8 *b, u32 id_at, u32 slot, u8 *balance, struct hf_links *sets)
{
    struct crc c;
    crc_table(&c);
    return clean_join(u,b,u+id_at,slot,&c,balance,sets);
}
