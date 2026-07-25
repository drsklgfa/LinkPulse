const config = window.LINKPULSE_CONFIG || { demoMode: true, apiBase: '', websocketBase: '' };
const DEMO_KEY = 'linkpulse-studio-demo-v1';
const PREFS_KEY = 'linkpulse-studio-prefs-v1';
const TOKEN_KEY = 'linkpulse-studio-auth-v1';
const daysShort = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];
const cities = ['Franca', 'São Paulo', 'Belo Horizonte', 'Curitiba', 'Rio de Janeiro', 'Campinas', 'Porto Alegre'];

const seed = {
  links: [
    { id: crypto.randomUUID(), title: 'Portfólio profissional', slug: 'portfolio', destination_url: 'https://github.com/', click_count: 12842, unique_count: 8941, state: 'active', campaign_id: 'campaign-1', tags: ['portfolio'] },
    { id: crypto.randomUUID(), title: 'Perfil no LinkedIn', slug: 'linkedin', destination_url: 'https://linkedin.com/', click_count: 7931, unique_count: 6120, state: 'active', campaign_id: 'campaign-2', tags: ['social'] },
    { id: crypto.randomUUID(), title: 'Plataforma SST', slug: 'projeto-sst', destination_url: 'https://example.com/sst', click_count: 4510, unique_count: 3302, state: 'active', campaign_id: 'campaign-1', tags: ['produto'] },
    { id: crypto.randomUUID(), title: 'Documentação da API', slug: 'api-docs', destination_url: 'https://example.com/docs', click_count: 1937, unique_count: 1522, state: 'paused', campaign_id: null, tags: ['docs'] }
  ],
  campaigns: [
    { id: 'campaign-1', name: 'Portfólio 2026', description: 'Lançamento e divulgação dos projetos.', color: '#8b5cf6', link_count: 2, click_count: 17352 },
    { id: 'campaign-2', name: 'Redes profissionais', description: 'Distribuição em canais profissionais.', color: '#22d3ee', link_count: 1, click_count: 7931 }
  ],
  series: [632, 810, 704, 1050, 947, 1282, 1140],
  activities: [
    { link_title: 'Portfólio profissional', slug: 'portfolio', country: 'Brazil', city: 'São Paulo', referrer: 'Direct', device: 'Mobile', occurred_at: new Date().toISOString(), is_unique: true },
    { link_title: 'Perfil no LinkedIn', slug: 'linkedin', country: 'Brazil', city: 'Belo Horizonte', referrer: 'linkedin.com', device: 'Desktop', occurred_at: new Date(Date.now() - 12000).toISOString(), is_unique: true },
    { link_title: 'Plataforma SST', slug: 'projeto-sst', country: 'Brazil', city: 'Curitiba', referrer: 'google.com', device: 'Mobile', occurred_at: new Date(Date.now() - 31000).toISOString(), is_unique: false }
  ],
  dimensions: {
    devices: [{ name: 'Mobile', value: 68, percentage: 68 }, { name: 'Desktop', value: 27, percentage: 27 }, { name: 'Tablet', value: 5, percentage: 5 }],
    browsers: [{ name: 'Chrome', value: 62, percentage: 62 }, { name: 'Safari', value: 22, percentage: 22 }, { name: 'Firefox', value: 10, percentage: 10 }, { name: 'Edge', value: 6, percentage: 6 }],
    countries: [{ name: 'Brazil', value: 76, percentage: 76 }, { name: 'Portugal', value: 12, percentage: 12 }, { name: 'United States', value: 8, percentage: 8 }, { name: 'Other', value: 4, percentage: 4 }],
    referrers: [{ name: 'Direct', value: 42, percentage: 42 }, { name: 'linkedin.com', value: 28, percentage: 28 }, { name: 'instagram.com', value: 19, percentage: 19 }, { name: 'Other', value: 11, percentage: 11 }]
  }
};

let demo = loadJson(DEMO_KEY, structuredClone(seed));
let prefs = loadJson(PREFS_KEY, { auto: true, notifications: true, baseUrl: 'lnkpulse.io', theme: 'dark' });
let auth = loadJson(TOKEN_KEY, null);
let data = { links: [], campaigns: [], summary: null };
let socket;
let autoTimer;

function loadJson(key, fallback) { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; } }
function saveDemo() { localStorage.setItem(DEMO_KEY, JSON.stringify(demo)); }
function savePrefs() { localStorage.setItem(PREFS_KEY, JSON.stringify(prefs)); }
function saveAuth(value) { auth = value; value ? localStorage.setItem(TOKEN_KEY, JSON.stringify(value)) : localStorage.removeItem(TOKEN_KEY); }
function fmt(value) { return new Intl.NumberFormat('pt-BR').format(Number(value || 0)); }
function escapeHtml(value) { return String(value ?? '').replace(/[&<>'"]/g, c => ({ '&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;' })[c]); }
function slugify(value) { return value.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9_-]+/g,'-').replace(/^-+|-+$/g,'').slice(0,80); }
function toast(message) { if (!prefs.notifications) return; const el = document.querySelector('#toast'); el.textContent = message; el.classList.add('show'); clearTimeout(el.timer); el.timer = setTimeout(() => el.classList.remove('show'), 2300); }
function shortUrl(link) { return link.short_url || `${prefs.baseUrl || 'lnkpulse.io'}/${link.slug}`; }
function relativeTime(value) { const seconds = Math.max(0, Math.round((Date.now() - new Date(value).getTime()) / 1000)); if (seconds < 5) return 'agora'; if (seconds < 60) return `${seconds}s`; if (seconds < 3600) return `${Math.floor(seconds / 60)}min`; return `${Math.floor(seconds / 3600)}h`; }

async function api(path, options = {}, retry = true) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (auth?.access_token) headers.Authorization = `Bearer ${auth.access_token}`;
  const response = await fetch(`${config.apiBase}${path}`, { ...options, headers });
  if (response.status === 401 && retry && auth?.refresh_token) {
    const refresh = await fetch(`${config.apiBase}/api/auth/refresh`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ refresh_token: auth.refresh_token }) });
    if (refresh.ok) { saveAuth(await refresh.json()); return api(path, options, false); }
    logout();
  }
  if (!response.ok) {
    let message = `Erro ${response.status}`;
    try { const body = await response.json(); message = body.error?.message || body.detail || message; } catch {}
    throw new Error(message);
  }
  if (response.status === 204) return null;
  return response;
}
async function apiJson(path, options = {}) { return (await api(path, options)).json(); }

function demoSummary() {
  const clicks = demo.links.reduce((sum, link) => sum + link.click_count, 0);
  const unique = demo.links.reduce((sum, link) => sum + link.unique_count, 0);
  return {
    totals: { clicks, unique, links: demo.links.length, active_links: demo.links.filter(l => l.state === 'active').length, ctr: clicks ? unique * 100 / clicks : 0 },
    comparison: { clicks: 16.2, unique: 11.8 },
    series: demo.series.map((clicks, index) => ({ label: daysShort[index], clicks, unique: Math.round(clicks * .72) })),
    top_links: [...demo.links].sort((a,b) => b.click_count - a.click_count).slice(0,8).map(l => ({ id:l.id,title:l.title,slug:l.slug,clicks:l.click_count,unique:l.unique_count })),
    devices: demo.dimensions.devices, browsers: demo.dimensions.browsers, countries: demo.dimensions.countries, referrers: demo.dimensions.referrers,
    recent_events: demo.activities
  };
}

async function loadAll() {
  if (config.demoMode) {
    data.links = demo.links;
    data.campaigns = demo.campaigns;
    data.summary = demoSummary();
    renderAll();
    return;
  }
  const days = Number(document.querySelector('#periodSelect').value || 30);
  const [links, campaigns, summary, me] = await Promise.all([
    apiJson('/api/links?size=100'), apiJson('/api/campaigns'), apiJson(`/api/analytics/dashboard?days=${days}`), apiJson('/api/auth/me')
  ]);
  data.links = links.items;
  data.campaigns = campaigns;
  data.summary = summary;
  const user = me.user; const workspace = me.workspaces[0];
  document.querySelector('#profileName').textContent = user.name;
  document.querySelector('#profileWorkspace').textContent = workspace?.name || 'Workspace';
  document.querySelector('#profileAvatar').textContent = user.name.split(/\s+/).map(x => x[0]).slice(0,2).join('').toUpperCase();
  renderAll();
}

function renderMetrics() {
  const t = data.summary?.totals || {};
  const c = data.summary?.comparison || {};
  const cards = [
    ['Cliques no período', fmt(t.clicks), `${c.clicks >= 0 ? '↑' : '↓'} ${Math.abs(c.clicks || 0)}% vs. anterior`, '↗'],
    ['Visitantes únicos', fmt(t.unique), `${c.unique >= 0 ? '↑' : '↓'} ${Math.abs(c.unique || 0)}% vs. anterior`, '◉'],
    ['Links ativos', fmt(t.active_links), `${fmt(t.links)} links cadastrados`, '⌁'],
    ['Taxa de unicidade', `${Number(t.ctr || 0).toFixed(1)}%`, config.demoMode ? 'Demonstração local' : 'Eventos processados', '⚡']
  ];
  document.querySelector('#metrics').innerHTML = cards.map(([label,value,info,icon]) => `<article class="metric"><span>${label}</span><i>${icon}</i><strong>${value}</strong><small>${info}</small></article>`).join('');
}
function renderChart() {
  const raw = data.summary?.series || [];
  const points = raw.length > 10 ? raw.filter((_,i) => i % Math.ceil(raw.length/10) === 0 || i === raw.length - 1).slice(-10) : raw;
  const max = Math.max(1, ...points.map(p => p.clicks));
  document.querySelector('#chartTotal').textContent = fmt(data.summary?.totals?.clicks);
  const trend = Number(data.summary?.comparison?.clicks || 0); const trendEl = document.querySelector('#chartTrend'); trendEl.textContent = `${trend >= 0 ? '+' : ''}${trend}%`;
  document.querySelector('#barChart').innerHTML = points.map(point => { const height = Math.max(5, Math.round(point.clicks / max * 88)); const label = /^\d{4}/.test(point.label) ? new Date(`${point.label}T12:00:00`).toLocaleDateString('pt-BR',{day:'2-digit',month:'2-digit'}) : point.label; return `<div class="bar-item" style="--height:${height}%"><b>${fmt(point.clicks)}</b><i style="height:${height}%"></i><small>${label}</small></div>`; }).join('');
}
function renderActivities() {
  const events = data.summary?.recent_events || [];
  document.querySelector('#activeVisitors').textContent = fmt(data.summary?.totals?.unique || 0);
  document.querySelector('#activityList').innerHTML = events.length ? events.slice(0,5).map(event => `<div class="activity"><i></i><span><b>${escapeHtml(event.country || event.city || 'Unknown')}</b><small>/${escapeHtml(event.slug)} · ${escapeHtml(event.device || '')}</small></span><time>${relativeTime(event.occurred_at)}</time></div>`).join('') : '<div class="realtime-empty">Aguardando o primeiro evento.</div>';
}
function stateLabel(state) { return ({ active:'Ativo',paused:'Pausado',archived:'Arquivado',expired:'Expirado',limit_reached:'Limite' })[state] || state; }
function linkRow(link, detailed = false) {
  const state = link.state || (link.is_active ? 'active' : 'paused');
  return `<div class="link-row" data-id="${link.id}"><span class="link-icon">↗</span><span class="link-main"><b>${escapeHtml(link.title)}</b><small>${escapeHtml(shortUrl(link))}</small></span><span class="link-stat"><b>${fmt(link.click_count)}</b><small>cliques</small></span>${detailed ? `<span class="link-stat"><b>${fmt(link.unique_count)}</b><small>únicos</small></span>` : ''}<span class="trend">${link.tags?.[0] ? '#'+escapeHtml(link.tags[0]) : 'real-time'}</span><span class="status ${state === 'active' ? 'active' : 'paused'}">● ${stateLabel(state)}</span><button class="link-action" data-simulate="${link.id}" title="Simular clique">＋</button></div>`;
}
function renderLinks() {
  const sorted = [...data.links].sort((a,b) => b.click_count - a.click_count);
  document.querySelector('#featuredLinks').innerHTML = sorted.length ? sorted.slice(0,4).map(l => linkRow(l)).join('') : '<div class="table-empty">Crie o primeiro link para começar.</div>';
  const term = (document.querySelector('#linkSearch')?.value || '').toLowerCase(); const filter = document.querySelector('#statusFilter')?.value || 'all';
  const filtered = data.links.filter(link => (!term || `${link.title} ${link.slug} ${link.destination_url}`.toLowerCase().includes(term)) && (filter === 'all' || link.state === filter));
  document.querySelector('#allLinks').innerHTML = filtered.length ? filtered.map(l => linkRow(l,true)).join('') : '<div class="table-empty">Nenhum link encontrado.</div>';
  document.querySelector('#linkCountBadge').textContent = data.links.length;
  document.querySelectorAll('[data-simulate]').forEach(button => button.addEventListener('click', () => simulateClick(button.dataset.simulate)));
}
function renderCampaigns() {
  const grid = document.querySelector('#campaignGrid');
  grid.innerHTML = data.campaigns.length ? data.campaigns.map(c => `<article class="campaign-card"><i style="background:${escapeHtml(c.color || '#8b5cf6')}"></i><span>CAMPANHA</span><strong>${escapeHtml(c.name)}</strong><small>${fmt(c.link_count)} links · ${fmt(c.click_count)} cliques</small><p>${escapeHtml(c.description || 'Sem descrição.')}</p></article>`).join('') : '<div class="table-empty">Nenhuma campanha criada.</div>';
  document.querySelector('#campaignSelect').innerHTML = '<option value="">Sem campanha</option>' + data.campaigns.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');
}
function renderDimension(selector, items) { document.querySelector(selector).innerHTML = (items?.length ? items : [{name:'Sem dados',value:0,percentage:0}]).map(item => `<div class="dimension-row"><span>${escapeHtml(item.name)}</span><i><b style="width:${Math.max(0,Math.min(100,item.percentage || 0))}%"></b></i><strong>${Number(item.percentage || 0).toFixed(1)}%</strong></div>`).join(''); }
function renderAnalytics() { renderDimension('#referrerList', data.summary?.referrers); renderDimension('#deviceList', data.summary?.devices); renderDimension('#countryList', data.summary?.countries); renderDimension('#browserList', data.summary?.browsers); }
function renderAll() { renderMetrics(); renderChart(); renderActivities(); renderLinks(); renderCampaigns(); renderAnalytics(); }

async function simulateClick(id) {
  const link = data.links.find(item => item.id === id) || data.links.find(item => item.state === 'active'); if (!link) return;
  try {
    if (config.demoMode) {
      link.click_count += 1; if (Math.random() > .3) link.unique_count += 1; demo.series[demo.series.length - 1] += 1;
      demo.activities.unshift({ link_title:link.title,slug:link.slug,country:'Brazil',city:cities[Math.floor(Math.random()*cities.length)],referrer:'portfolio-demo',device:Math.random()>.5?'Mobile':'Desktop',occurred_at:new Date().toISOString(),is_unique:true }); demo.activities = demo.activities.slice(0,20); saveDemo(); await loadAll();
    } else { await apiJson(`/api/links/${link.id}/simulate`, { method:'POST' }); await loadAll(); }
    toast(`Novo acesso em /${link.slug}`);
  } catch (error) { toast(error.message); }
}
async function createLink(form) {
  const fd = new FormData(form); const title = String(fd.get('title')); let slug = String(fd.get('slug') || '').trim(); if (!slug && config.demoMode) slug = slugify(title) || `link-${Math.random().toString(36).slice(2,7)}`;
  const payload = { title, destination_url:String(fd.get('destination_url')), slug: slug || null, campaign_id:String(fd.get('campaign_id') || '') || null, tags:String(fd.get('tags') || '').split(',').map(x=>x.trim()).filter(Boolean), expires_at: fd.get('expires_at') ? new Date(String(fd.get('expires_at'))).toISOString() : null };
  if (config.demoMode) { if (demo.links.some(l => l.slug === payload.slug)) throw new Error('Esse alias já está em uso.'); demo.links.unshift({id:crypto.randomUUID(),...payload,slug:payload.slug,click_count:0,unique_count:0,state:'active'}); saveDemo(); }
  else await apiJson('/api/links',{method:'POST',body:JSON.stringify(payload)});
  form.reset(); document.querySelector('#createDialog').close(); await loadAll(); toast(`Link /${payload.slug || 'gerado'} criado.`);
}
async function createCampaign(form) {
  const fd = new FormData(form); const payload = { name:String(fd.get('name')), description:String(fd.get('description') || '') || null, color:String(fd.get('color') || '#8b5cf6') };
  if (config.demoMode) { demo.campaigns.unshift({id:crypto.randomUUID(),...payload,link_count:0,click_count:0}); saveDemo(); }
  else await apiJson('/api/campaigns',{method:'POST',body:JSON.stringify(payload)});
  form.reset(); document.querySelector('#campaignDialog').close(); await loadAll(); toast('Campanha criada.');
}

function setView(name) { document.querySelectorAll('.view').forEach(v => v.classList.remove('active-view')); document.querySelector(`#${name}View`)?.classList.add('active-view'); document.querySelectorAll('.nav-item').forEach(i => i.classList.toggle('active',i.dataset.view===name)); const titles={overview:['Visão geral','Acompanhe seus links em tempo real.'],links:['Meus links','Crie, organize e acompanhe todos os destinos.'],campaigns:['Campanhas','Agrupe links e compare resultados.'],analytics:['Analytics','Entenda quem acessa e de onde vem.'],docs:['Arquitetura','Veja como o produto funciona por dentro.'],settings:['Configurações','Personalize a experiência.']}; document.querySelector('#pageTitle').textContent=titles[name][0]; document.querySelector('#pageSubtitle').textContent=titles[name][1]; document.querySelector('#sidebar').classList.remove('open'); location.hash=name; }
function setConnection(online, label) { const badge=document.querySelector('#connectionBadge'); badge.classList.toggle('online',online); badge.querySelector('span').textContent=label; }
function connectSocket() {
  if (config.demoMode || !auth?.access_token) { setConnection(true,'Demo local'); return; }
  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'; const base = config.websocketBase || `${protocol}//${location.host}`;
  socket?.close(); socket = new WebSocket(`${base}/ws/analytics?token=${encodeURIComponent(auth.access_token)}`);
  socket.onopen=()=>setConnection(true,'Tempo real'); socket.onclose=()=>{setConnection(false,'Reconectando');setTimeout(connectSocket,3500)}; socket.onerror=()=>setConnection(false,'Offline');
  socket.onmessage=async event=>{ try { const payload=JSON.parse(event.data); if(payload.type==='click.recorded'){toast(`Clique em /${payload.data.slug}`);await loadAll();} } catch{} };
}
function logout() { saveAuth(null); socket?.close(); if (!config.demoMode) document.querySelector('#authOverlay').classList.remove('hidden'); }
function startAuto() { clearInterval(autoTimer); if(config.demoMode && prefs.auto) autoTimer=setInterval(()=>simulateClick(),12000); }

async function init() {
  document.documentElement.dataset.theme=prefs.theme; document.querySelector('#autoSimulation').checked=prefs.auto; document.querySelector('#notifications').checked=prefs.notifications; document.querySelector('#baseUrl').value=prefs.baseUrl;
  const demoMode = config.demoMode; document.querySelector('#modePill').textContent=demoMode?'DEMO':'LIVE'; document.querySelector('#modePill').classList.toggle('demo',demoMode); document.querySelector('#sidebarMode').textContent=demoMode?'DEMO MODE':'FULL STACK'; document.querySelector('#modeDescription').textContent=demoMode?'Os dados ficam salvos apenas neste navegador.':'Dados persistentes, cache, fila e WebSocket ativos.'; document.querySelector('#resetDemo').style.display=demoMode?'block':'none'; document.querySelector('#logoutButton').style.display=demoMode?'none':'block'; document.querySelector('#noticeTitle').textContent=demoMode?'Modo demonstração ativo.':'Arquitetura executável.'; document.querySelector('#noticeText').textContent=demoMode?'Explore o produto sem instalar ou contratar serviços.':'API, banco, cache, worker e WebSockets estão conectados.';
  const docsLink = document.querySelector('#apiDocsLink'); if (demoMode && docsLink) { docsLink.href = '#docs'; docsLink.target = '_self'; docsLink.addEventListener('click', event => { event.preventDefault(); toast('OpenAPI está disponível em /docs no modo full stack.'); }); }
  if (!demoMode && !auth?.access_token) document.querySelector('#authOverlay').classList.remove('hidden'); else { try { await loadAll(); connectSocket(); } catch { logout(); } }
  startAuto();
}

document.querySelectorAll('.nav-item').forEach(item=>item.addEventListener('click',()=>setView(item.dataset.view))); document.querySelectorAll('[data-go]').forEach(item=>item.addEventListener('click',()=>setView(item.dataset.go)));
document.querySelector('#mobileMenu').addEventListener('click',()=>document.querySelector('#sidebar').classList.toggle('open')); document.querySelector('#dismissNotice').addEventListener('click',e=>e.currentTarget.closest('.notice').remove()); document.querySelector('#themeToggle').addEventListener('click',()=>{prefs.theme=prefs.theme==='dark'?'light':'dark';document.documentElement.dataset.theme=prefs.theme;savePrefs()});
document.querySelector('#linkSearch').addEventListener('input',renderLinks); document.querySelector('#statusFilter').addEventListener('change',renderLinks); document.querySelector('#periodSelect').addEventListener('change',()=>loadAll().catch(e=>toast(e.message))); document.querySelector('#simulateGlobal').addEventListener('click',()=>simulateClick()); document.querySelector('#resetDemo').addEventListener('click',()=>{demo=structuredClone(seed);saveDemo();loadAll();toast('Dados restaurados.')}); document.querySelector('#logoutButton').addEventListener('click',logout);
const createDialog=document.querySelector('#createDialog'); ['#openCreate','#openCreateAlt'].forEach(s=>document.querySelector(s).addEventListener('click',()=>createDialog.showModal())); ['#closeCreate','#cancelCreate'].forEach(s=>document.querySelector(s).addEventListener('click',()=>createDialog.close())); document.querySelector('#createForm').addEventListener('submit',async e=>{e.preventDefault();try{await createLink(e.currentTarget)}catch(error){toast(error.message)}});
const campaignDialog=document.querySelector('#campaignDialog'); document.querySelector('#openCampaign').addEventListener('click',()=>campaignDialog.showModal()); ['#closeCampaign','#cancelCampaign'].forEach(s=>document.querySelector(s).addEventListener('click',()=>campaignDialog.close())); document.querySelector('#campaignForm').addEventListener('submit',async e=>{e.preventDefault();try{await createCampaign(e.currentTarget)}catch(error){toast(error.message)}});
document.querySelector('#saveSettings').addEventListener('click',()=>{prefs.auto=document.querySelector('#autoSimulation').checked;prefs.notifications=document.querySelector('#notifications').checked;prefs.baseUrl=document.querySelector('#baseUrl').value.trim()||'lnkpulse.io';savePrefs();renderLinks();startAuto();toast('Preferências salvas.')});
document.querySelector('#exportCsv').addEventListener('click',async()=>{if(config.demoMode){toast('No modo real, o CSV contém os eventos persistidos.');return;}try{const response=await api('/api/analytics/export.csv');const blob=await response.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='linkpulse-analytics.csv';a.click();URL.revokeObjectURL(url)}catch(error){toast(error.message)}});
document.querySelector('#loginForm').addEventListener('submit',async e=>{e.preventDefault();const fd=new FormData(e.currentTarget);const errorEl=document.querySelector('#authError');errorEl.textContent='';try{const response=await fetch(`${config.apiBase}/api/auth/login`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:String(fd.get('email')),password:String(fd.get('password'))})});const body=await response.json();if(!response.ok)throw new Error(body.error?.message||body.detail||'Não foi possível entrar.');saveAuth(body);document.querySelector('#authOverlay').classList.add('hidden');await loadAll();connectSocket()}catch(error){errorEl.textContent=error.message}});

const initialView = location.hash.replace('#',''); if (['overview','links','campaigns','analytics','docs','settings'].includes(initialView)) setView(initialView); init();
