function admin() {
  const fmtBRL = v => 'R$ ' + (Number(v) || 0).toFixed(2).replace('.', ',');
  const fmtTime = iso => {
    if (!iso) return '';
    const d = new Date(iso);
    if (isNaN(d)) return '';
    return d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  };
  const dayLabelByWeekday = {
    0: 'Segunda-feira',
    1: 'Terça-feira',
    2: 'Quarta-feira',
    3: 'Quinta-feira',
    4: 'Sexta-feira',
    5: 'Sábado',
    6: 'Domingo',
  };
  const CATEGORY_COLORS = {
    'pizzas-salgadas': '#C8151B',
    'pizzas-doces': '#7B3F6E',
    'bebidas': '#1B5E8A',
    'sobremesas': '#E67E22',
    'esfihas': '#8B4513',
    'combos': '#27AE60',
  };

  const CSRF_TOKEN = document.querySelector('meta[name="csrf-token"]')?.content || '';

  async function api(method, path, body, isForm) {
    const init = { method, headers: {} };
    if (CSRF_TOKEN && method !== 'GET' && method !== 'HEAD') {
      init.headers['X-CSRF-Token'] = CSRF_TOKEN;
    }
    if (body !== undefined) {
      if (isForm) { init.body = body; }
      else { init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(body); }
    }
    const res = await fetch(path, init);
    if (!res.ok) {
      let detail = '';
      try { detail = (await res.json()).detail || ''; } catch { try { detail = await res.text(); } catch {} }
      const err = new Error(`${res.status} ${detail}`);
      err.status = res.status; err.detail = detail;
      throw err;
    }
    if (res.status === 204) return null;
    return res.json();
  }

  return {
    page: 'dashboard',
    currentTime: '',
    loading: { summary: false, orders: false, products: false, reports: false, settings: false, hours: false, sizes: false, edges: false, zones: false, banners: false },
    saving: { product: false, order: false, settings: false, hours: false, image: false, size: false, edge: false, zone: false, senha: false, banner: false },
    senhaForm: { nova: '', confirma: '' },
    errors: {},
    _audioCtx: null,

    summary: { today: {}, month: {}, products: {} },
    orders: [],
    productsList: [],
    categories: [],
    pizzaSizes: [],
    pizzaEdges: [],
    deliveryZones: [],
    neighborhoodsMaster: [],
    banners: [],
    bannerModal: false,
    editingBanner: {},
    sizeModal: false,
    edgeModal: false,
    zoneModal: false,
    editingSize: {},
    editingEdge: {},
    editingZone: {},
    settings: {
      store_name: '', store_phone: '', store_address: '', delivery_fee: '0.00',
      payment_methods: '', telegram_chat_id: '', banner_text: '',
      free_delivery_min: '', delivery_time: '', whatsapp: '', instagram: ''
    },
    integrationKeys: ['mp_access_token', 'mp_webhook_secret', 'mp_notification_url'],
    integrationLabels: {
      mp_access_token: 'Mercado Pago — Access Token',
      mp_webhook_secret: 'Mercado Pago — Webhook Secret',
      mp_notification_url: 'Mercado Pago — Notification URL',
    },
    secretsConfigured: { mp_access_token: false, mp_webhook_secret: false, mp_notification_url: false },
    secretsInput: { mp_access_token: '', mp_webhook_secret: '', mp_notification_url: '' },
    secretsShow: { mp_access_token: false, mp_webhook_secret: false, mp_notification_url: false },
    hours: [],
    reports: { weekly: { days: [] }, categories: [], top: [] },

    dialog: { show: false, title: '', message: '', type: 'alert',
              confirmLabel: 'OK', cancelLabel: 'Cancelar', _resolve: null },

    showAlert(message, title = 'Atenção') {
      return new Promise(resolve => {
        this.dialog = { show: true, title, message, type: 'alert',
                        confirmLabel: 'OK', cancelLabel: '', _resolve: resolve };
      });
    },
    askConfirm(message, title = 'Confirmar', { confirmLabel = 'Confirmar', cancelLabel = 'Cancelar' } = {}) {
      return new Promise(resolve => {
        this.dialog = { show: true, title, message, type: 'confirm',
                        confirmLabel, cancelLabel, _resolve: resolve };
      });
    },
    _dialogResolve(value) {
      const r = this.dialog._resolve;
      this.dialog = { ...this.dialog, show: false, _resolve: null };
      if (r) r(value);
    },

    selectedOrder: null,
    productModal: false,
    editingProduct: {},
    pendingImageFile: null,
    orderFilter: 'todos',
    orderSearch: '',
    ordersPagination: { page: 1, page_size: 10, total: 0, total_pages: 0 },
    productCategory: 'todos',
    productSearch: '',
    productsPagination: { page: 1, page_size: 20, total: 0, total_pages: 0 },

    orderFilters: [
      { key: 'todos',      label: 'Todos', icon: 'ph-list' },
      { key: 'aguardando', label: 'Aguardando', icon: 'ph-hourglass' },
      { key: 'pago',       label: 'Pago', icon: 'ph-check-circle' },
      { key: 'preparo',    label: 'Em preparo', icon: 'ph-fire' },
      { key: 'entrega',    label: 'Saiu p/ entrega', icon: 'ph-motorcycle' },
      { key: 'entregue',   label: 'Entregue', icon: 'ph-package' },
      { key: 'cancelado',  label: 'Cancelado', icon: 'ph-x-circle' },
    ],
    orderStatuses: [
      { key: 'aguardando', label: 'Aguardando pagamento' },
      { key: 'pago',       label: 'Pago / Confirmado' },
      { key: 'preparo',    label: 'Em preparo' },
      { key: 'entrega',    label: 'Saiu p/ entrega' },
      { key: 'entregue',   label: 'Entregue' },
      { key: 'cancelado',  label: 'Cancelado' },
    ],

    get pageTitle() {
      return {
        dashboard: 'Dashboard',
        pedidos: 'Pedidos',
        produtos: 'Produtos',
        tamanhos: 'Tamanhos de pizza',
        bordas: 'Bordas recheadas',
        fretes: 'Fretes e Zonas',
        relatorios: 'Relatórios',
        config: 'Configurações',
      }[this.page] || '';
    },
    get pendingCount() {
      return (this.summary.today?.pending || 0) + (this.summary.today?.in_delivery || 0);
    },
    get filteredOrders() {
      // Filtragem agora server-side; retorna a página corrente.
      return this.orders;
    },
    recentOrders: [],
    get filteredProducts() {
      // Filtragem agora server-side; retorna a página corrente.
      return this.productsList;
    },
    get productsPageNumbers() {
      const total = this.productsPagination.total_pages || 1;
      const cur = this.productsPagination.page;
      const range = 2;
      const out = [];
      const lo = Math.max(1, cur - range);
      const hi = Math.min(total, cur + range);
      if (lo > 1) { out.push(1); if (lo > 2) out.push('…'); }
      for (let i = lo; i <= hi; i++) out.push(i);
      if (hi < total) { if (hi < total - 1) out.push('…'); out.push(total); }
      return out;
    },
    goToProductsPage(page) {
      const p = Math.max(1, Math.min(page, this.productsPagination.total_pages || 1));
      if (p === this.productsPagination.page) return;
      this.productsPagination.page = p;
      this.loadProducts();
    },
    get topProductLabel() {
      const t = this.reports.top[0];
      return t ? `${t.name} · ${t.qty} un` : '—';
    },
    get cancellationRate() {
      const month = this.summary.month?.orders || 0;
      const c = this.summary.today?.cancelled || 0;
      return month > 0 ? Math.round((c / month) * 1000) / 10 : 0;
    },
    get weekData() {
      const days = this.reports.weekly.days || [];
      const max = Math.max(...days.map(d => d.revenue), 0) || 1;
      const todayWeekday = (new Date().getDay() + 6) % 7;
      return days.map(d => ({
        day: d.label, val: this._kfmt(d.revenue),
        pct: Math.round((d.revenue / max) * 100), today: d.weekday === todayWeekday,
        revenue: d.revenue,
      }));
    },
    get weekdayData() {
      const days = this.reports.weekly.days || [];
      const max = Math.max(...days.map(d => d.orders), 0) || 1;
      return days.map(d => ({ day: d.label, val: d.orders, pct: Math.round((d.orders / max) * 100) }));
    },
    get salesByCategory() {
      return (this.reports.categories || []).map(c => ({
        name: c.label, pct: c.pct,
        value: fmtBRL(c.revenue),
        color: CATEGORY_COLORS[c.slug] || '#888',
      }));
    },
    get topProducts() {
      return (this.reports.top || []).slice(0, 5).map(t => ({ name: t.name, qty: t.qty, revenue: fmtBRL(t.revenue) }));
    },
    get storeOpen() {
      const now = new Date();
      const wd = (now.getDay() + 6) % 7;
      const today = (this.hours || []).find(h => h.weekday === wd);
      if (!today || !today.open || !today.from || !today.to) return false;
      const [fh, fm] = today.from.split(':').map(Number);
      const [th, tm] = today.to.split(':').map(Number);
      const minutesNow = now.getHours() * 60 + now.getMinutes();
      const fromMin = fh * 60 + fm;
      const toMin = th * 60 + tm;
      if (toMin <= fromMin) return minutesNow >= fromMin || minutesNow < toMin;
      return minutesNow >= fromMin && minutesNow < toMin;
    },
    get fmtMonthRevenue() { return fmtBRL(this.summary.month?.revenue); },
    get fmtTodayRevenue() { return fmtBRL(this.summary.today?.revenue); },
    get avgTicketMonth() {
      const m = this.summary.month?.orders || 0;
      const r = this.summary.month?.revenue || 0;
      return m > 0 ? fmtBRL(r / m) : '—';
    },

    _kfmt(v) {
      if (v >= 1000) return (v / 1000).toFixed(1).replace('.', ',') + 'k';
      return Math.round(v);
    },
    fmtBRL,

    statusClass(s) {
      return { aguardando: 's-aguardando', pago: 's-pago', preparo: 's-preparo', entrega: 's-entrega', entregue: 's-entregue', cancelado: 's-cancelado' }[s] || '';
    },
    statusHtml(s) {
      const labels = { aguardando: 'Aguardando', pago: 'Pago', preparo: 'Em preparo', entrega: 'Em entrega', entregue: 'Entregue', cancelado: 'Cancelado' };
      return `<span class="status-dot"></span>${labels[s] || s}`;
    },

    _shapeOrder(row) {
      const qty = row.items_qty || 0;
      const cnt = row.items_count || 0;
      const itemsLabel = cnt === 0 ? '—' : `${qty} item${qty === 1 ? '' : 's'} (${cnt} sabor${cnt === 1 ? '' : 'es'})`;
      return {
        id: row.id,
        client: row.customer?.name || '',
        phone: row.customer?.phone || '',
        items: itemsLabel,
        total: fmtBRL(row.total),
        rawTotal: row.total,
        status: row.status,
        time: fmtTime(row.created_at),
        notes: row.notes,
      };
    },
    _shapeOrderDetail(row) {
      return {
        ...this._shapeOrder(row),
        items: (row.items || []).map(i => `${i.qty}× ${i.product_name}`).join(' + '),
        orderItems: (row.items || []).map(i => ({
          name: i.size_label ? `${i.product_name} (${i.size_label})` : i.product_name,
          qty: i.qty,
          unit: fmtBRL(i.unit_price),
          sub: fmtBRL(i.subtotal),
        })),
      };
    },

    async loadSummary({ silent = false } = {}) {
      if (!silent) this.loading.summary = true;
      this.errors.summary = null;
      try { this.summary = await api('GET', '/admin/api/summary'); }
      catch (e) { this.errors.summary = e.message; }
      finally { if (!silent) this.loading.summary = false; }
    },
    async loadOrders({ silent = false } = {}) {
      if (!silent) this.loading.orders = true;
      this.errors.orders = null;
      try {
        const params = new URLSearchParams({
          page: String(this.ordersPagination.page),
          page_size: String(this.ordersPagination.page_size),
        });
        if (this.orderFilter && this.orderFilter !== 'todos') params.set('status', this.orderFilter);
        if (this.orderSearch) params.set('q', this.orderSearch);
        const data = await api('GET', `/admin/api/orders?${params.toString()}`);
        this.orders = (data.items || []).map(o => this._shapeOrder(o));
        this.ordersPagination.total = data.total || 0;
        this.ordersPagination.total_pages = data.total_pages || 1;
        this.ordersPagination.page = data.page || 1;
      } catch (e) { this.errors.orders = e.message; }
      finally { if (!silent) this.loading.orders = false; }
    },
    goToOrdersPage(page) {
      const p = Math.max(1, Math.min(page, this.ordersPagination.total_pages || 1));
      if (p === this.ordersPagination.page) return;
      this.ordersPagination.page = p;
      this.loadOrders();
    },
    get ordersPageNumbers() {
      const total = this.ordersPagination.total_pages || 1;
      const cur = this.ordersPagination.page;
      const range = 2;
      const out = [];
      const lo = Math.max(1, cur - range);
      const hi = Math.min(total, cur + range);
      if (lo > 1) { out.push(1); if (lo > 2) out.push('…'); }
      for (let i = lo; i <= hi; i++) out.push(i);
      if (hi < total) { if (hi < total - 1) out.push('…'); out.push(total); }
      return out;
    },
    async loadProducts({ silent = false } = {}) {
      if (!silent) this.loading.products = true;
      this.errors.products = null;
      try {
        const params = new URLSearchParams({
          active: 'all',
          page: String(this.productsPagination.page),
          page_size: String(this.productsPagination.page_size),
        });
        if (this.productCategory && this.productCategory !== 'todos') params.set('category', this.productCategory);
        if (this.productSearch) params.set('q', this.productSearch);
        const data = await api('GET', `/admin/api/products?${params.toString()}`);
        const items = Array.isArray(data) ? data : (data.items || []);
        this.productsList = items.map(p => ({
          id: p.id,
          name: p.name,
          description: p.description || '',
          category: p.category_label,
          category_slug: p.category_slug,
          category_id: p.category_id,
          priceLabel: p.base_price !== null ? `a partir de ${fmtBRL(p.base_price)}` : fmtBRL(p.unit_price),
          unit_price: p.unit_price,
          base_price: p.base_price,
          image: p.image_key,
          image_url: p.image_url,
          active: !!p.active,
          popular: !!p.popular,
        }));
        if (!Array.isArray(data)) {
          this.productsPagination.total = data.total || 0;
          this.productsPagination.total_pages = data.total_pages || 1;
          this.productsPagination.page = data.page || 1;
        }
      } catch (e) { this.errors.products = e.message; }
      finally { if (!silent) this.loading.products = false; }
    },
    async loadReports({ silent = false } = {}) {
      if (!silent) this.loading.reports = true;
      this.errors.reports = null;
      try {
        const [w, c, t] = await Promise.all([
          api('GET', '/admin/api/reports/weekly'),
          api('GET', '/admin/api/reports/categories'),
          api('GET', '/admin/api/reports/top?limit=5'),
        ]);
        this.reports = { weekly: w, categories: c, top: t };
      } catch (e) { this.errors.reports = e.message; }
      finally { if (!silent) this.loading.reports = false; }
    },
    async loadSettings() {
      this.loading.settings = true; this.errors.settings = null;
      try {
        const s = await api('GET', '/admin/api/settings');
        Object.keys(this.settings).forEach(k => { this.settings[k] = s[k] ?? ''; });
        const secrets = s._secrets || {};
        this.integrationKeys.forEach(k => {
          const v = secrets[k] ?? '';
          this.secretsInput[k] = v;
          this.secretsConfigured[k] = !!v;
          this.secretsShow[k] = false;
        });
      } catch (e) { this.errors.settings = e.message; }
      finally { this.loading.settings = false; }
    },
    async loadCategories() {
      try {
        this.categories = await api('GET', '/admin/api/categories');
      } catch {}
    },
    async loadPizzaSizes() {
      this.loading.sizes = true;
      try { this.pizzaSizes = await api('GET', '/admin/api/pizza-sizes'); }
      catch (e) { this.errors.sizes = e.message; }
      finally { this.loading.sizes = false; }
    },
    async loadPizzaEdges() {
      this.loading.edges = true;
      try { this.pizzaEdges = await api('GET', '/admin/api/pizza-edges'); }
      catch (e) { this.errors.edges = e.message; }
      finally { this.loading.edges = false; }
    },

    openNewSize() {
      this.editingSize = { id: null, size_key: '', label: '', multiplier: 1, allow_half: true, sort_order: 0 };
      this.sizeModal = true;
    },
    openEditSize(s) {
      this.editingSize = { ...s };
      this.sizeModal = true;
    },
    async saveSize() {
      this.saving.size = true;
      try {
        const body = {
          size_key: (this.editingSize.size_key || '').trim().toUpperCase(),
          label: (this.editingSize.label || '').trim(),
          multiplier: String(this.editingSize.multiplier || '0'),
          allow_half: !!this.editingSize.allow_half,
          sort_order: Number(this.editingSize.sort_order || 0),
        };
        if (this.editingSize.id) {
          await api('PATCH', `/admin/api/pizza-sizes/${this.editingSize.id}`, body);
        } else {
          await api('POST', '/admin/api/pizza-sizes', body);
        }
        this.sizeModal = false;
        await this.loadPizzaSizes();
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Tamanho salvo', message: 'Atualizado com sucesso.' });
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      } finally { this.saving.size = false; }
    },
    async deleteSize(s) {
      const ok = await this.askConfirm(`Remover tamanho ${s.size_key}?`, 'Confirmar', { confirmLabel: 'Remover' });
      if (!ok) return;
      try {
        await api('DELETE', `/admin/api/pizza-sizes/${s.id}`);
        await this.loadPizzaSizes();
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Tamanho removido' });
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      }
    },

    openNewEdge() {
      this.editingEdge = { id: null, slug: '', name: '', extra_price: 0, sort_order: 0, active: true };
      this.edgeModal = true;
    },
    openEditEdge(e) {
      this.editingEdge = { ...e };
      this.edgeModal = true;
    },
    async saveEdge() {
      this.saving.edge = true;
      try {
        const body = {
          slug: (this.editingEdge.slug || '').trim().toLowerCase(),
          name: (this.editingEdge.name || '').trim(),
          extra_price: String(this.editingEdge.extra_price || '0'),
          sort_order: Number(this.editingEdge.sort_order || 0),
          active: !!this.editingEdge.active,
        };
        if (this.editingEdge.id) {
          await api('PATCH', `/admin/api/pizza-edges/${this.editingEdge.id}`, body);
        } else {
          await api('POST', '/admin/api/pizza-edges', body);
        }
        this.edgeModal = false;
        await this.loadPizzaEdges();
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Borda salva', message: 'Atualizada com sucesso.' });
      } catch (err) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: err.detail || err.message });
      } finally { this.saving.edge = false; }
    },
    async toggleEdgeActive(e) {
      try {
        await api('PATCH', `/admin/api/pizza-edges/${e.id}`, { active: !e.active });
        await this.loadPizzaEdges();
      } catch (err) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: err.detail || err.message });
      }
    },
    async deleteEdge(e) {
      const ok = await this.askConfirm(`Remover borda "${e.name}"?`, 'Confirmar', { confirmLabel: 'Remover' });
      if (!ok) return;
      try {
        await api('DELETE', `/admin/api/pizza-edges/${e.id}`);
        await this.loadPizzaEdges();
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Borda removida' });
      } catch (err) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: err.detail || err.message });
      }
    },
    async loadDeliveryZones() {
      this.loading.zones = true;
      try {
        const [zones, master] = await Promise.all([
          api('GET', '/admin/api/delivery-zones'),
          fetch('/api/neighborhoods').then(r => r.json()).catch(() => []),
        ]);
        this.deliveryZones = zones;
        this.neighborhoodsMaster = Array.isArray(master) ? master : [];
      }
      catch (e) { this.errors.zones = e.message; }
      finally { this.loading.zones = false; }
    },
    openNewZone() {
      this.editingZone = { id: null, name: '', fee: '0.00', free_delivery_min: '0.00', active: true, neighborhoods: [], _tagInput: '', _cepInput: '', _cepLoading: false };
      this.zoneModal = true;
    },
    openEditZone(z) {
      this.editingZone = { ...z, neighborhoods: [...(z.neighborhoods || [])], _tagInput: '', _cepInput: '', _cepLoading: false };
      this.zoneModal = true;
    },
    addZoneTag() {
      const name = (this.editingZone._tagInput || '').trim();
      if (!name || this.editingZone.neighborhoods.includes(name)) { this.editingZone._tagInput = ''; return; }
      this.editingZone.neighborhoods.push(name);
      this.editingZone._tagInput = '';
    },
    removeZoneTag(name) {
      this.editingZone.neighborhoods = this.editingZone.neighborhoods.filter(n => n !== name);
    },
    async lookupZoneCep() {
      const cep = (this.editingZone._cepInput || '').replace(/\D/g, '');
      if (cep.length !== 8) return;
      this.editingZone._cepLoading = true;
      try {
        const res = await fetch(`https://viacep.com.br/ws/${cep}/json/`);
        const d = await res.json();
        if (d.erro || !d.bairro) { this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'CEP não encontrado ou sem bairro' }); return; }
        if (!this.editingZone.neighborhoods.includes(d.bairro)) this.editingZone.neighborhoods.push(d.bairro);
        this.editingZone._cepInput = '';
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Bairro adicionado', message: d.bairro });
      } catch {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro ao buscar CEP' });
      } finally { this.editingZone._cepLoading = false; }
    },
    async saveZone() {
      this.saving.zone = true;
      try {
        const neighborhoods = this.editingZone.neighborhoods;
        const body = {
          name: (this.editingZone.name || '').trim(),
          fee: String(this.editingZone.fee || '0'),
          free_delivery_min: String(this.editingZone.free_delivery_min || '0'),
          neighborhoods,
        };
        if (this.editingZone.id) {
          body.active = !!this.editingZone.active;
          await api('PATCH', `/admin/api/delivery-zones/${this.editingZone.id}`, body);
        } else {
          await api('POST', '/admin/api/delivery-zones', body);
        }
        this.zoneModal = false;
        await this.loadDeliveryZones();
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Zona salva', message: 'Atualizada com sucesso.' });
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      } finally { this.saving.zone = false; }
    },
    async toggleZoneActive(z) {
      try {
        await api('PATCH', `/admin/api/delivery-zones/${z.id}`, { active: !z.active });
        await this.loadDeliveryZones();
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      }
    },
    async deleteZone(z) {
      const ok = await this.askConfirm(`Remover zona "${z.name}"?`, 'Confirmar', { confirmLabel: 'Remover' });
      if (!ok) return;
      try {
        await api('DELETE', `/admin/api/delivery-zones/${z.id}`);
        await this.loadDeliveryZones();
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Zona removida' });
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      }
    },

    async loadHours() {
      this.loading.hours = true; this.errors.hours = null;
      try {
        const list = await api('GET', '/admin/api/business-hours');
        const byDay = Object.fromEntries(list.map(h => [h.weekday, h]));
        this.hours = [0, 1, 2, 3, 4, 5, 6].map(wd => {
          const h = byDay[wd] || { id: null, weekday: wd, open: false, opens_at: null, closes_at: null };
          return {
            id: h.id ?? null,
            weekday: wd,
            day: dayLabelByWeekday[wd],
            open: !!h.open,
            from: (h.opens_at || '').slice(0, 5),
            to: (h.closes_at || '').slice(0, 5),
          };
        });
      } catch (e) { this.errors.hours = e.message; }
      finally { this.loading.hours = false; }
    },

    async saveSettings() {
      this.saving.settings = true;
      try {
        const values = { ...this.settings };
        this.integrationKeys.forEach(k => {
          values[k] = (this.secretsInput[k] || '').trim();
        });
        await api('PATCH', '/admin/api/settings', { values });
        await this.loadSettings();
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Configurações salvas', message: 'Atualizado com sucesso.' });
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      } finally { this.saving.settings = false; }
    },

    formatPhone(value) {
      const d = (value || '').replace(/\D/g, '').slice(0, 11);
      if (d.length === 0) return '';
      if (d.length <= 2) return `(${d}`;
      if (d.length <= 6) return `(${d.slice(0, 2)}) ${d.slice(2)}`;
      if (d.length <= 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`;
      return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`;
    },
    async saveHours() {
      this.saving.hours = true;
      try {
        const days = this.hours.map(h => ({
          ...(h.id ? { id: h.id } : {}),
          weekday: h.weekday,
          open: h.open,
          opens_at: h.open ? (h.from || null) : null,
          closes_at: h.open ? (h.to || null) : null,
        }));
        await api('PUT', '/admin/api/business-hours', { days });
        await this.loadHours();
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Horários salvos', message: 'Atualizado com sucesso.' });
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      } finally { this.saving.hours = false; }
    },

    async openOrder(order) {
      this.saving.order = false;
      try {
        const detail = await api('GET', `/admin/api/orders/${order.id}`);
        this.selectedOrder = this._shapeOrderDetail(detail);
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      }
    },
    async refreshAfterOrder() {
      await Promise.all([
        this.loadSummary({ silent: true }),
        this.loadOrders({ silent: true }),
        this.loadReports({ silent: true }),
      ]);
      this._knownOrderIds = new Set(this.orders.map(o => o.id));
    },
    async refreshAfterProduct() {
      await Promise.all([
        this.loadSummary({ silent: true }),
        this.loadProducts({ silent: true }),
        this.loadReports({ silent: true }),
      ]);
    },
    async updateOrderStatus(order) {
      try {
        await api('PATCH', `/admin/api/orders/${order.id}`, { status: order.status });
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Status atualizado', message: `Pedido #${order.id}` });
        await this.refreshAfterOrder();
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
        await this.loadOrders();
      }
    },
    async saveSelectedOrder() {
      if (!this.selectedOrder) return;
      this.saving.order = true;
      try {
        await api('PATCH', `/admin/api/orders/${this.selectedOrder.id}`, {
          status: this.selectedOrder.status,
          notes: this.selectedOrder.notes || null,
        });
        await this.refreshAfterOrder();
        this.selectedOrder = null;
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Pedido salvo', message: '' });
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      } finally { this.saving.order = false; }
    },

    openNewProduct() {
      this.editingProduct = {
        id: null, name: '', description: '', category_id: this.categories[0]?.id || null,
        unit_price: '', base_price: '', image_key: '', popular: false, active: true,
        priceMode: 'unit',
        edgeCombos: new Set(),
      };
      this.pendingImageFile = null;
      this.productModal = true;
    },
    async editProduct(p) {
      this.editingProduct = {
        id: p.id, name: p.name, description: p.description || '',
        category_id: p.category_id,
        unit_price: p.unit_price ?? '',
        base_price: p.base_price ?? '',
        image_key: p.image || '',
        popular: !!p.popular,
        active: !!p.active,
        image_url: p.image_url,
        priceMode: p.base_price !== null ? 'base' : 'unit',
        edgeCombos: new Set(),
      };
      this.pendingImageFile = null;
      this.productModal = true;
      try {
        const data = await api('GET', `/admin/api/products/${p.id}/edges`);
        const set = new Set();
        for (const c of (data.combos || [])) {
          set.add(`${c.size_id}-${c.edge_id}`);
        }
        this.editingProduct.edgeCombos = set;
      } catch {}
    },
    isPizzaCategory(catId) {
      const cat = this.categories.find(c => c.id === catId);
      return !!(cat && (cat.slug || '').startsWith('pizzas'));
    },
    toggleEdgeCombo(sizeId, edgeId) {
      const key = `${sizeId}-${edgeId}`;
      const set = new Set(this.editingProduct.edgeCombos || []);
      if (set.has(key)) set.delete(key); else set.add(key);
      this.editingProduct.edgeCombos = set;
    },
    edgeComboHas(sizeId, edgeId) {
      return (this.editingProduct.edgeCombos || new Set()).has(`${sizeId}-${edgeId}`);
    },
    onProductImageSelected(event) {
      const file = event.target.files?.[0];
      if (!file) return;
      if (!['image/jpeg','image/png','image/gif'].includes(file.type)) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Formato inválido', message: 'Use JPG, PNG ou GIF.' });
        return;
      }
      if (file.size > 5 * 1024 * 1024) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Arquivo grande', message: 'Máximo 5MB.' });
        return;
      }
      this.pendingImageFile = file;
    },
    async saveProduct() {
      if (this.saving.product) return;
      this.saving.product = true;
      try {
        const e = this.editingProduct;
        const payload = {
          category_id: Number(e.category_id),
          name: e.name,
          description: e.description || null,
          image_key: e.image_key || null,
          popular: !!e.popular,
          active: !!e.active,
          unit_price: e.priceMode === 'unit' && e.unit_price !== '' ? String(e.unit_price) : null,
          base_price: e.priceMode === 'base' && e.base_price !== '' ? String(e.base_price) : null,
        };
        let saved;
        if (e.id) {
          saved = await api('PATCH', `/admin/api/products/${e.id}`, payload);
        } else {
          saved = await api('POST', '/admin/api/products', payload);
        }
        if (this.pendingImageFile) {
          const fd = new FormData();
          fd.append('file', this.pendingImageFile);
          this.saving.image = true;
          await api('POST', `/admin/api/products/${saved.id}/image`, fd, true);
          this.saving.image = false;
        }
        if (this.isPizzaCategory(payload.category_id)) {
          const combos = Array.from(this.editingProduct.edgeCombos || []).map(k => {
            const [size_id, edge_id] = k.split('-').map(Number);
            return { size_id, edge_id };
          });
          await api('PUT', `/admin/api/products/${saved.id}/edges`, { combos });
        }
        await this.refreshAfterProduct();
        this.productModal = false;
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: e.id ? 'Produto atualizado' : 'Produto criado', message: saved.name });
      } catch (err) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: err.detail || err.message });
      } finally { this.saving.product = false; this.saving.image = false; }
    },
    async deleteProduct(id) {
      const ok = await this.askConfirm(
        'Esta ação desativa o produto e ele deixa de aparecer no cardápio. Tem certeza?',
        'Desativar produto?',
        { confirmLabel: 'Desativar', cancelLabel: 'Cancelar' },
      );
      if (!ok) return;
      try {
        await api('DELETE', `/admin/api/products/${id}`);
        await this.refreshAfterProduct();
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Produto desativado', message: '' });
      } catch (err) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: err.detail || err.message });
      }
    },
    async toggleProductActive(p) {
      try {
        await api('PATCH', `/admin/api/products/${p.id}`, { active: !p.active });
        p.active = !p.active;
        await this.loadSummary({ silent: true });
      } catch (err) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: err.detail || err.message });
      }
    },

    imageBg(key) {
      const palettes = {
        'esfiha': '#8B4513', 'pizza': '#C8151B', 'combo': '#E67E22', 'bebida': '#1B5E8A',
      };
      const k = key || '';
      const hit = Object.keys(palettes).find(x => k.startsWith(x));
      return hit ? palettes[hit] : '#888';
    },
    imageEmoji(key) {
      if (!key) return '🍽️';
      if (key.startsWith('pizza')) return '🍕';
      if (key.startsWith('esfiha')) return '🫓';
      if (key.startsWith('combo')) return '🎁';
      if (key.startsWith('bebida')) return '🥤';
      return '🍽️';
    },

    _pollIntervalMs: 15000,
    _pollTimer: null,
    _polling: false,
    _knownOrderIds: new Set(),

    _shouldPoll() {
      if (typeof document !== 'undefined' && document.hidden) return false;
      return this.page === 'dashboard' || this.page === 'pedidos';
    },
    async _fetchRecentOrderIds() {
      try {
        const data = await api('GET', '/admin/api/orders?page=1&page_size=20');
        return new Set((data.items || []).map(o => o.id));
      } catch { return null; }
    },
    async loadRecentOrders({ silent = false } = {}) {
      try {
        const data = await api('GET', '/admin/api/orders?page=1&page_size=6');
        this.recentOrders = (data.items || []).map(o => this._shapeOrder(o));
      } catch (e) { if (!silent) this.errors.recentOrders = e.message; }
    },
    _playNewOrderSound() {
      try {
        if (!this._audioCtx) this._audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const ctx = this._audioCtx;
        const notes = [880, 1108];
        notes.forEach((freq, i) => {
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.type = 'sine';
          osc.frequency.value = freq;
          const t = ctx.currentTime + i * 0.18;
          gain.gain.setValueAtTime(0, t);
          gain.gain.linearRampToValueAtTime(0.35, t + 0.01);
          gain.gain.exponentialRampToValueAtTime(0.001, t + 0.5);
          osc.start(t);
          osc.stop(t + 0.5);
        });
      } catch {}
    },

    async _pollTick() {
      if (this._polling || !this._shouldPoll()) return;
      this._polling = true;
      try {
        const before = this._knownOrderIds;
        const [recent] = await Promise.all([
          this._fetchRecentOrderIds(),
          this.loadSummary({ silent: true }),
          this.loadOrders({ silent: true }),
          this.loadRecentOrders({ silent: true }),
          this.loadReports({ silent: true }),
        ]);
        if (recent === null) return;
        const newIds = [...recent].filter(id => !before.has(id));
        this._knownOrderIds = recent;
        if (before.size > 0 && newIds.length > 0) {
          this._playNewOrderSound();
          this.showToast({
            type: 'success', icon: 'ph ph-bell-ringing',
            title: newIds.length === 1 ? 'Novo pedido' : `${newIds.length} novos pedidos`,
            message: newIds.map(i => '#' + i).join(', '),
            duration: 6000,
          });
        }
      } finally {
        this._polling = false;
      }
    },

    async init() {
      const tick = () => {
        const now = new Date();
        this.currentTime = now.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
      };
      tick(); setInterval(tick, 30000);

      await Promise.all([
        this.loadSummary(),
        this.loadOrders(),
        this.loadRecentOrders(),
        this.loadProducts(),
        this.loadReports(),
        this.loadSettings(),
        this.loadHours(),
        this.loadCategories(),
        this.loadPizzaSizes(),
        this.loadPizzaEdges(),
        this.loadDeliveryZones(),
      ]);
      const recent = await this._fetchRecentOrderIds();
      this._knownOrderIds = recent || new Set(this.orders.map(o => o.id));

      let _searchTimer = null;
      this.$watch('orderFilter', () => {
        this.ordersPagination.page = 1;
        this.loadOrders();
      });
      this.$watch('orderSearch', () => {
        clearTimeout(_searchTimer);
        _searchTimer = setTimeout(() => {
          this.ordersPagination.page = 1;
          this.loadOrders();
        }, 350);
      });
      this.$watch('ordersPagination.page_size', () => {
        this.ordersPagination.page = 1;
        this.loadOrders();
      });
      let _prodSearchTimer = null;
      this.$watch('productCategory', () => {
        this.productsPagination.page = 1;
        this.loadProducts();
      });
      this.$watch('productSearch', () => {
        clearTimeout(_prodSearchTimer);
        _prodSearchTimer = setTimeout(() => {
          this.productsPagination.page = 1;
          this.loadProducts();
        }, 350);
      });
      this.$watch('productsPagination.page_size', () => {
        this.productsPagination.page = 1;
        this.loadProducts();
      });

      this._pollTimer = setInterval(() => this._pollTick(), this._pollIntervalMs);
      if (typeof document !== 'undefined') {
        document.addEventListener('visibilitychange', () => {
          if (!document.hidden) this._pollTick();
        });
      }
    },

    async changeSenha() {
      if (!this.senhaForm.nova || !this.senhaForm.confirma) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: 'Preencha todos os campos.' });
        return;
      }
      if (this.senhaForm.nova !== this.senhaForm.confirma) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: 'Nova senha e confirmação não coincidem.' });
        return;
      }
      this.saving.senha = true;
      try {
        await api('POST', '/admin/api/change-password', {
          new_password: this.senhaForm.nova,
        });
        this.senhaForm = { nova: '', confirma: '' };
        this.showToast({ type: 'success', icon: 'ph ph-check-circle', title: 'Senha alterada', message: 'Sua senha foi atualizada com sucesso.' });
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      } finally { this.saving.senha = false; }
    },

    // banners
    async loadBanners() {
      this.loading.banners = true;
      try {
        this.banners = await api('GET', '/admin/api/banners');
      } finally { this.loading.banners = false; }
    },
    openNewBanner() {
      this.editingBanner = { id: null, title: '', link_url: '', sort_order: this.banners.length, active: 1, _preview: null, _file: null, _uploading: false };
      this.bannerModal = true;
    },
    openEditBanner(b) {
      this.editingBanner = { ...b, _preview: null, _file: null, _uploading: false };
      this.bannerModal = true;
    },
    setBannerFile(event) {
      const file = event.target.files[0];
      if (!file) return;
      this.editingBanner._file = file;
      const reader = new FileReader();
      reader.onload = e => { this.editingBanner._preview = e.target.result; };
      reader.readAsDataURL(file);
    },
    handleBannerPaste(event) {
      if (!this.bannerModal) return;
      const items = event.clipboardData?.items;
      if (!items) return;
      for (const item of items) {
        if (item.type.startsWith('image/')) {
          const file = item.getAsFile();
          this.editingBanner._file = file;
          const reader = new FileReader();
          reader.onload = e => { this.editingBanner._preview = e.target.result; };
          reader.readAsDataURL(file);
          event.preventDefault();
          break;
        }
      }
    },
    async _uploadBannerImageFile(bannerId, file) {
      const form = new FormData();
      form.append('file', file);
      const res = await fetch(`/admin/api/banners/${bannerId}/image`, {
        method: 'POST',
        headers: { 'X-CSRF-Token': CSRF_TOKEN },
        body: form,
      });
      if (!res.ok) { const err = await res.json(); throw err; }
      return await res.json();
    },
    async saveBanner() {
      this.saving.banner = true;
      try {
        const payload = {
          title: this.editingBanner.title || null,
          link_url: this.editingBanner.link_url || null,
          sort_order: this.editingBanner.sort_order ?? 0,
          active: this.editingBanner.active ?? 1,
        };
        let banner;
        if (this.editingBanner.id) {
          banner = await api('PATCH', `/admin/api/banners/${this.editingBanner.id}`, payload);
          const idx = this.banners.findIndex(b => b.id === banner.id);
          if (idx !== -1) this.banners[idx] = { ...this.banners[idx], ...banner, _uploading: false };
          banner = this.banners.find(b => b.id === banner.id) || banner;
        } else {
          banner = await api('POST', '/admin/api/banners', payload);
          banner = { ...banner, _uploading: false };
          this.banners.push(banner);
        }
        if (this.editingBanner._file) {
          banner._uploading = true;
          try {
            const data = await this._uploadBannerImageFile(banner.id, this.editingBanner._file);
            banner.image_url = data.image_url + '?v=' + Date.now();
          } finally { banner._uploading = false; }
        }
        this.bannerModal = false;
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      } finally { this.saving.banner = false; }
    },
    async toggleBannerActive(b) {
      b.active = b.active === 1 ? 0 : 1;
      try {
        await api('PATCH', `/admin/api/banners/${b.id}`, {
          title: b.title, link_url: b.link_url, sort_order: b.sort_order, active: b.active,
        });
      } catch (e) {
        b.active = b.active === 1 ? 0 : 1;
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      }
    },
    async deleteBanner(b) {
      if (!confirm(`Excluir banner "${b.title || b.id}"?`)) return;
      try {
        await api('DELETE', `/admin/api/banners/${b.id}`);
        this.banners = this.banners.filter(x => x.id !== b.id);
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro', message: e.detail || e.message });
      }
    },
    async _saveBannerOrder() {
      for (let i = 0; i < this.banners.length; i++) {
        const b = this.banners[i];
        if (b.sort_order !== i) {
          b.sort_order = i;
          await api('PATCH', `/admin/api/banners/${b.id}`, {
            title: b.title, link_url: b.link_url, sort_order: i, active: b.active,
          });
        }
      }
    },
    async moveBannerUp(idx) {
      if (idx === 0) return;
      [this.banners[idx - 1], this.banners[idx]] = [this.banners[idx], this.banners[idx - 1]];
      this.banners = [...this.banners];
      await this._saveBannerOrder();
    },
    async moveBannerDown(idx) {
      if (idx === this.banners.length - 1) return;
      [this.banners[idx], this.banners[idx + 1]] = [this.banners[idx + 1], this.banners[idx]];
      this.banners = [...this.banners];
      await this._saveBannerOrder();
    },
    async uploadBannerImage(b, event) {
      const file = event.target.files[0];
      if (!file) return;
      b._uploading = true;
      try {
        const data = await this._uploadBannerImageFile(b.id, file);
        b.image_url = data.image_url + '?v=' + Date.now();
      } catch (e) {
        this.showToast({ type: 'error', icon: 'ph ph-warning', title: 'Erro no upload', message: e.detail || e.message || 'Falha ao enviar imagem' });
      } finally { b._uploading = false; }
    },

    // toasts
    toasts: [],
    showToast({ type, icon, title, message, duration = 4000 }) {
      const id = Date.now() + Math.random();
      this.toasts.push({ id, type, icon, title, message, duration });
      setTimeout(() => this.removeToast(id), duration);
    },
    removeToast(id) {
      this.toasts = this.toasts.filter(t => t.id !== id);
    },
  };
}
