// 격자 배선기(F, B, 필요할 때만 In1): 막는 선을 걷어내고 다시 긋는 방식(rip-up & reroute). 입력(stdin, mm):
//  S net layer(0=F 1=B 2=둘 다) x1 y1 x2 y2 r   패드(사각형 + 둥근 여유 r)
//  Z (S와 같음)                                 구리 면 자리(다른 그물 금지)
//  H net x y r                                 구멍
//  E x1 y1 x2 y2                               기판 밖, 배선 금지 사각형
//  N net 폭 간격 비아비용 아랫면비용 잠금        그물 연결(잠금 1 = 걷어내지 않음)
//  V net x y 폭                                이 패드에서 가장 가까운 곳에 비아 1개(안쪽 면 연결용)
// 인자: 제한 시간(초). 출력: T net layer(0=F 1=B 2=In1) x1 y1 x2 y2 w / W net x y / X net 실패
#include <bits/stdc++.h>
using namespace std;
const double G = 0.1, VR = 0.25, VH = 0.15; const int W = 1395, H = 900, A = W*H, ALL = 9, NL = 3;   // 층 0=F 1=B 2=In1
enum { PAD, ZONE, SEG };
struct Sh { int net, l; double x1, y1, x2, y2, r; int k; };
struct Job { char t; int net; double w, cl, vc, e; int lock; double x, y; vector<Sh> sh; vector<array<double,2>> via; bool done = false; int rip = 0; };
struct Ho { double x, y, r; int net; };
vector<Sh> S; vector<Ho> Hs; vector<array<double,4>> E; vector<Job> Q;
vector<uint8_t> bl[NL], vb, so[NL], sv; vector<float> hist(NL*A);
static double dist(double px, double py, const Sh& s) {
  if (s.k == SEG) { double dx = s.x2 - s.x1, dy = s.y2 - s.y1, L = dx*dx + dy*dy, t = L ? max(0., min(1., ((px-s.x1)*dx + (py-s.y1)*dy) / L)) : 0; return hypot(px - s.x1 - t*dx, py - s.y1 - t*dy) - s.r; }
  double dx = max({s.x1 - px, 0., px - s.x2}), dy = max({s.y1 - py, 0., py - s.y2}); return hypot(dx, dy) - s.r; }
static double segseg(const Sh& a, const Sh& b) {
  auto o = [](double ax, double ay, double bx, double by, double cx, double cy) { return (bx-ax)*(cy-ay) - (by-ay)*(cx-ax); };
  double p = o(a.x1,a.y1,a.x2,a.y2,b.x1,b.y1), q = o(a.x1,a.y1,a.x2,a.y2,b.x2,b.y2), r = o(b.x1,b.y1,b.x2,b.y2,a.x1,a.y1), s = o(b.x1,b.y1,b.x2,b.y2,a.x2,a.y2);
  if (p*q < 0 && r*s < 0) return -1; return min({dist(a.x1,a.y1,b) - a.r, dist(a.x2,a.y2,b) - a.r, dist(b.x1,b.y1,a) - b.r, dist(b.x2,b.y2,a) - b.r}); }
static void mark(vector<uint8_t>& m, const Sh& s, double d) {
  double R = s.r + d; int c = max(0, (int)floor((min(s.y1,s.y2) - R) / G)), e = min(H-1, (int)ceil((max(s.y1,s.y2) + R) / G));
  for (int y = c; y <= e; y++) { double lo = min(s.x1,s.x2), hi = max(s.x1,s.x2);
    if (s.k == SEG && fabs(s.y2-s.y1) > 1e-6) { double t1 = (y*G - 1.5*R - s.y1) / (s.y2-s.y1), t2 = (y*G + 1.5*R - s.y1) / (s.y2-s.y1); if (t1 > t2) swap(t1, t2); t1 = max(0., min(1., t1)); t2 = max(0., min(1., t2)); double a = s.x1 + t1*(s.x2-s.x1), b = s.x1 + t2*(s.x2-s.x1); lo = min(a,b); hi = max(a,b); }
    int a = max(0, (int)floor((lo - R) / G)), b = min(W-1, (int)ceil((hi + R) / G)); for (int x = a; x <= b; x++) if (dist(x*G, y*G, s) < d - 1e-6) m[y*W+x] = 1; } }
static void build(const Job& j, bool hard) {
  double hw = j.w/2; for (auto& m : bl) m.assign(A, 0); for (auto& m : so) m.assign(A, 0); vb.assign(A, 0); sv.assign(A, 0);
  for (auto& s : S) { if (s.net != j.net) { for (int l = 0; l < NL; l++) if (s.l == ALL || s.l == l) mark(bl[l], s, hw + j.cl); mark(vb, s, VR + j.cl); } else if (s.k == PAD && s.l != ALL) mark(vb, s, VR + .05); }
  for (auto& h : Hs) { Sh s{0, ALL, h.x, h.y, h.x, h.y, h.r, SEG}; mark(vb, s, VH + .26); if (h.net != j.net) for (auto& m : bl) mark(m, s, hw + .26); }
  for (auto& q : E) { Sh s{0, ALL, q[0], q[1], q[2], q[3], 0, ZONE}; for (auto& m : bl) mark(m, s, hw + .51); mark(vb, s, VR + .51); }
  bool in = j.t == 'N' && !j.lock && j.w <= .2 && j.cl < .2; for (int y = 0; y < H; y++) for (int x = in ? 1000 : 0; x < W; x++) bl[2][y*W+x] = 1;   // In1: 아날로그 구역(x>100)은 금지
  for (auto& o : Q) if (o.done && &o != &j) { bool h = hard || o.lock; double cl = max(o.cl, j.cl);
    if (o.net == j.net) { for (auto& v : o.via) mark(vb, {0, ALL, v[0], v[1], v[0], v[1], VH, SEG}, VH + .26); continue; }
    for (auto& s : o.sh) { for (int l = 0; l < NL; l++) if (s.l == ALL || s.l == l) mark(h ? bl[l] : so[l], s, hw + cl); mark(h ? vb : sv, s, VR + cl); } } }
static void emit(Job& j, vector<int>& path) {
  size_t i = 0; while (i + 1 < path.size()) { int l = path[i]/A, p = path[i]%A, q = path[i+1]%A;
    if (path[i+1]/A != l) { double x = p%W*G, y = p/W*G; j.sh.push_back({j.net, ALL, x, y, x, y, VR, SEG}); j.via.push_back({x, y}); i++; continue; }
    int d = q - p; size_t k = i + 1; while (k + 1 < path.size() && path[k+1]/A == l && path[k+1] - path[k] == d) k++;
    int e = path[k]%A; j.sh.push_back({j.net, l, p%W*G, p/W*G, e%W*G, e/W*G, j.w/2, SEG}); i = k; } }
static void cells(const Sh& s, double w, vector<int>& out) {
  for (int l = 0; l < NL; l++) if (s.l == ALL || s.l == l) { double in = -min(min(s.x2-s.x1, s.y2-s.y1)/2 + s.r - .06, w/2 - .05);
    int a = max(0, (int)floor((min(s.x1,s.x2)-s.r)/G)), b = min(W-1, (int)ceil((max(s.x1,s.x2)+s.r)/G)), c = max(0, (int)floor((min(s.y1,s.y2)-s.r)/G)), e = min(H-1, (int)ceil((max(s.y1,s.y2)+s.r)/G));
    for (int y = c; y <= e; y++) for (int x = a; x <= b; x++) { double D = s.k == SEG ? dist(x*G, y*G, {0,0,s.x1,s.y1,s.x2,s.y2,0,SEG}) : s.r > 0 ? dist(x*G, y*G, s) : max({s.x1-s.r-x*G, x*G-s.x2-s.r, s.y1-s.r-y*G, y*G-s.y2-s.r});
      if (D <= (s.k == SEG ? .03 : in) + 1e-9 && !bl[l][y*W+x]) out.push_back(l*A + y*W + x); } } }
static bool touch(const Sh& a, const Sh& b) { if (a.l != ALL && b.l != ALL && a.l != b.l) return false;
  if (b.k == SEG) { for (int k = 0; k <= 40; k++) { double t = k/40.; if (dist(b.x1 + t*(b.x2-b.x1), b.y1 + t*(b.y2-b.y1), a) <= .02) return true; } return false; }
  if (a.k == SEG) return false; return min(a.x2+a.r, b.x2+b.r) > max(a.x1-a.r, b.x1-b.r) + .05 && min(a.y2+a.r, b.y2+b.r) > max(a.y1-a.r, b.y1-b.r) + .05; }
static vector<float> d(NL*A); static vector<int> pr(NL*A), tg(NL*A);
// src에서 tg>=0(또는 V: 비아 자리)까지 최단 경로
static int search(const Job& j, vector<int>& src, double pf) {
  fill(d.begin(), d.end(), 1e9f); priority_queue<pair<float,int>, vector<pair<float,int>>, greater<>> pq; for (int s : src) { d[s] = 0; pr[s] = -1; pq.push({0, s}); }
  static vector<float> vd; if (j.t == 'V') vd.assign(1, 0); int fin = -1; float fc = 1e9;
  while (!pq.empty()) { auto [c0, u] = pq.top(); pq.pop(); if (c0 > d[u]) continue; int l = u/A, p = u%A, x = p%W, y = p/W;
    if (j.t == 'V') { if (c0 >= fc) return fin; if (c0 > 400) break; if (!vb[p]) { float c = c0 + (sv[p] ? 3*pf + hist[p] + hist[A+p] : 0); if (c < fc) { fc = c; fin = u; } } }
    else { if (tg[u] >= 0) return u; for (int m = 0; m < NL; m++) if (m != l && !vb[p] && !bl[m][p]) { int o = m*A + p; float n = c0 + j.vc + (sv[p] ? 3*pf + hist[p] + hist[A+p] : 0); if (n < d[o]) { d[o] = n; pr[o] = u; pq.push({n, o}); } } }
    int pd = pr[u] >= 0 && pr[u]/A == l ? p - pr[u]%A : 0;
    for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) if (a || b) { int X = x+a, Y = y+b; if (X < 0 || Y < 0 || X >= W || Y >= H || bl[l][Y*W+X]) continue; int v = l*A+Y*W+X;
      float n = c0 + (a && b ? 1.4142f : 1) * (l == 2 ? 3 : l ? j.e : 1) + (pd && pd != b*W+a ? .6f : 0) + (so[l][Y*W+X] ? pf + hist[v] : 0); if (n < d[v]) { d[v] = n; pr[v] = u; pq.push({n, v}); } } }
  return fin; }
static int route(Job& j, bool hard, double pf) {                  // 반환: 못 이은 조각 수
  j.sh.clear(); j.via.clear(); build(j, hard); int miss = 0;
  vector<Sh> T; for (auto& s : S) if (s.net == j.net) T.push_back(s);
  auto walk = [&](int u) { vector<int> p; for (; u >= 0; u = pr[u]) { p.push_back(u); if (so[u/A][u%A]) hist[u] += 2; } return p; };
  if (j.t == 'V') { vector<int> src; for (auto& s : T) if (s.k == PAD && dist(j.x, j.y, s) <= .01) cells(s, j.w, src); int h = search(j, src, pf); if (h < 0) return 1; auto p = walk(h); p.insert(p.begin(), h < A ? h + A : h - A); emit(j, p); j.done = true; return 0; }
  for (auto& o : Q) if (o.done && &o != &j && o.net == j.net) T.insert(T.end(), o.sh.begin(), o.sh.end());
  vector<int> uf(T.size()); iota(uf.begin(), uf.end(), 0); function<int(int)> F = [&](int a) { return uf[a] == a ? a : uf[a] = F(uf[a]); };
  for (size_t a = 0; a < T.size(); a++) for (size_t b = 0; b < T.size(); b++) if (a != b && touch(T[a], T[b])) uf[F(a)] = F(b);
  set<int> dead;
  for (;;) { map<int, vector<int>> g; for (size_t i = 0; i < T.size(); i++) g[F(i)].push_back(i);
    for (auto it = g.begin(); it != g.end();) { bool pad = false; for (int i : it->second) pad |= T[i].k == PAD; if (!pad || dead.count(it->first)) it = g.erase(it); else ++it; }
    if (g.size() < 2) break; auto st = min_element(g.begin(), g.end(), [](auto& a, auto& b) { return a.second.size() < b.second.size(); });
    fill(tg.begin(), tg.end(), -1); vector<int> src, tmp; for (int i : st->second) cells(T[i], j.w, src);
    for (auto& [k, v] : g) if (k != st->first) for (int i : v) { tmp.clear(); cells(T[i], j.w, tmp); for (int u : tmp) tg[u] = k; }
    int h = search(j, src, pf); if (h < 0) { miss++; dead.insert(st->first); continue; }
    int B = tg[h], a0 = st->first; size_t n0 = j.sh.size(); auto p = walk(h); emit(j, p); for (size_t i = n0; i < j.sh.size(); i++) { T.push_back(j.sh[i]); uf.push_back(B); } uf[a0] = B;
    for (size_t i = n0; i < j.sh.size(); i++) if (j.sh[i].l == ALL) mark(vb, {0, ALL, j.sh[i].x1, j.sh[i].y1, j.sh[i].x1, j.sh[i].y1, VH, SEG}, VH + .26); }
  j.done = true; return miss; }
int main(int argc, char** argv) {
  double lim = argc > 1 ? atof(argv[1]) : 300; string c; map<string,int> id; vector<string> nm; auto I = [&](const string& s) { if (!id.count(s)) { id[s] = nm.size(); nm.push_back(s); } return id[s]; }; I("-");
  while (cin >> c) { string n; if (c != "E") cin >> n;
    if (c == "S" || c == "Z") { Sh s; cin >> s.l >> s.x1 >> s.y1 >> s.x2 >> s.y2 >> s.r; if (s.l == 2) s.l = ALL; s.net = I(n); s.k = c == "S" ? PAD : ZONE; S.push_back(s); }
    else if (c == "H") { Ho h; cin >> h.x >> h.y >> h.r; h.net = I(n); Hs.push_back(h); }
    else if (c == "E") { array<double,4> q; for (auto& v : q) cin >> v; E.push_back(q); }
    else if (c == "N") { Job j{}; j.t = 'N'; cin >> j.w >> j.cl >> j.vc >> j.e >> j.lock; j.net = I(n); Q.push_back(j); }
    else if (c == "V") { Job j{}; j.t = 'V'; cin >> j.x >> j.y >> j.w; j.cl = .16; j.e = 1; j.net = I(n); Q.push_back(j); } }
  deque<int> q; for (int k = 1; k >= 0; k--) for (char t : {'N', 'V'}) for (size_t i = 0; i < Q.size(); i++) if (Q[i].lock == k && Q[i].t == t) { if (!k && t == 'V') continue; q.push_back(i); }
  { size_t L = 0; while (L < q.size() && Q[q[L]].lock) L++; deque<int> v; for (size_t i = 0; i < Q.size(); i++) if (Q[i].t == 'V') v.push_back(i); q.insert(q.begin() + L, v.begin(), v.end()); }
  auto t0 = chrono::steady_clock::now(); auto el = [&] { return chrono::duration<double>(chrono::steady_clock::now() - t0).count(); }; int n = 0; map<int,int> bad;
  while (!q.empty() && el() < lim) { int i = q.front(); q.pop_front(); Job& j = Q[i]; double pf = 6 + min(30., n / 100.); int m = route(j, false, pf); bad[i] = m; if (++n % 200 == 0) fprintf(stderr, "%d회 %.0f초 대기 %zu\n", n, el(), q.size());
    for (size_t k = 0; k < Q.size(); k++) { Job& o = Q[k]; if (!o.done || o.net == j.net || o.lock) continue; bool hit = false; double cl = max(o.cl, j.cl);
      for (auto& a : j.sh) { for (auto& b : o.sh) if ((a.l == ALL || b.l == ALL || a.l == b.l) && segseg(a, b) < cl - .002) { hit = true; break; } if (hit) break; }
      if (hit) { o.done = false; o.sh.clear(); o.via.clear(); o.rip++; q.push_back(k); } } }
  if (getenv("HEAT")) for (int l = 0; l < NL; l++) { map<pair<int,int>,double> m; for (int p = 0; p < A; p++) m[{p/W/30, p%W/30}] += hist[l*A+p]; vector<pair<double,pair<int,int>>> v; for (auto& [k, x] : m) v.push_back({x, k}); sort(v.rbegin(), v.rend()); for (int i = 0; i < 14; i++) fprintf(stderr, "%c x%d y%d %.0f\n", "FBI"[l], v[i].second.second*3, v[i].second.first*3, v[i].first); }
  fprintf(stderr, "끝 %d회 %.0f초 대기 %zu\n", n, el(), q.size());
  for (int i : q) bad[i] = route(Q[i], true, 0);                  // 시간이 다 되면 남은 것은 빈 길로만
  for (size_t i = 0; i < Q.size(); i++) { Job& j = Q[i]; const char* s = nm[j.net].c_str();
    for (auto& a : j.sh) if (a.l == ALL) printf("W %s %.2f %.2f\n", s, a.x1, a.y1); else printf("T %s %d %.2f %.2f %.2f %.2f %.2f\n", s, a.l, a.x1, a.y1, a.x2, a.y2, a.r*2);
    for (int k = 0; k < bad[i]; k++) { if (j.t == 'V') printf("X %s %.2f %.2f via\n", s, j.x, j.y); else printf("X %s\n", s); } } }
