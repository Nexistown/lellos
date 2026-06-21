// ═══════════════════════════════════════════════════════════
//  CATALOG — Alpine app()
// ═══════════════════════════════════════════════════════════
function _readMenuData() {
  const tag = document.getElementById('menu-data');
  if (!tag) return { categories: {}, image_palettes: {}, edges: [], edges_by_product: {} };
  try {
    return JSON.parse(tag.textContent);
  } catch (e) {
    console.error('menu-data parse error', e);
    return { categories: {}, image_palettes: {}, edges: [], edges_by_product: {} };
  }
}

function _readStoreStatus() {
  const tag = document.getElementById('store-status');
  if (!tag) return { open: true, message: null };
  try {
    return JSON.parse(tag.textContent);
  } catch { return { open: true, message: null }; }
}

function _readStoreConfig() {
  const tag = document.getElementById('store-config');
  if (!tag) return { delivery_fee: 0, free_delivery_min: 0 };
  try {
    return JSON.parse(tag.textContent);
  } catch { return { delivery_fee: 0, free_delivery_min: 0 }; }
}

const STORAGE_KEYS = { cart: 'lellos:cart', customer: 'lellos:customer' };
function _readStorage(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch { return fallback; }
}
function _writeStorage(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch {}
}
function _clearStorage(key) {
  try { localStorage.removeItem(key); } catch {}
}

function app() {
  const data = _readMenuData();
  const MENU_DATA = data.categories || {};
  const IMAGE_PALETTES = data.image_palettes || {};
  const EDGES = Array.isArray(data.edges) ? data.edges : [];
  const EDGES_BY_PRODUCT = data.edges_by_product || {};
  const EDGES_BY_ID = Object.fromEntries(EDGES.map(e => [e.id, e]));
  const STORE_STATUS = _readStoreStatus();
  const STORE_CONFIG = _readStoreConfig();
  const firstKey = Object.keys(MENU_DATA)[0] || '';
  const persistedCart = _readStorage(STORAGE_KEYS.cart, []);
  const persistedCustomer = _readStorage(STORAGE_KEYS.customer, {
    name: '', phone: '',
    cep: '', street: '', number: '', complement: '',
    neighborhood: '', city: '', state: '',
  });

  return {
    // ── State ──────────────────────────────
    menu:           MENU_DATA,
    palettes:       IMAGE_PALETTES,
    activeCategory: firstKey,
    searchQuery:    '',
    cart:           Array.isArray(persistedCart) ? persistedCart : [],
    selectedItem:   null,
    selectedCat:    null,
    showCart:       false,
    showCheckout:   false,
    storeOpen:      !!STORE_STATUS.open,
    storeMessage:   STORE_STATUS.message || '',
    deliveryFeeRaw: Number(STORE_CONFIG.delivery_fee || 0),
    freeDeliveryMin: Number(STORE_CONFIG.free_delivery_min || 0),

    // modal state
    selectedSize: null,
    selectedEdgeId: null,
    isHalfHalf:   false,
    halfItem:     null,
    searchHalf:   '',
    qty:          1,
    edges:        EDGES,
    edgesById:    EDGES_BY_ID,
    edgesByProduct: EDGES_BY_PRODUCT,

    // checkout
    customerName:         persistedCustomer?.name || '',
    customerPhone:        persistedCustomer?.phone || '',
    customerCep:          persistedCustomer?.cep || '',
    customerStreet:       persistedCustomer?.street || '',
    customerNumber:       persistedCustomer?.number || '',
    customerComplement:   persistedCustomer?.complement || '',
    customerNeighborhood: persistedCustomer?.neighborhood || '',
    customerNeighborhoodIsOther: false,
    customerCity:         persistedCustomer?.city || '',
    customerState:        persistedCustomer?.state || '',
    cepLoading:           false,
    deliveryZones:        [],
    neighborhoodsMaster:  [],
    mercadoPagoUrl: 'https://www.mercadopago.com.br/checkout/v1/redirect?pref_id=SEU_ID_AQUI',

    // dialog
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

    async init() {
      this.$watch('cart', v => _writeStorage(STORAGE_KEYS.cart, v));
      const persistCustomer = () => _writeStorage(STORAGE_KEYS.customer, {
        name: this.customerName, phone: this.customerPhone,
        cep: this.customerCep, street: this.customerStreet,
        number: this.customerNumber, complement: this.customerComplement,
        neighborhood: this.customerNeighborhood, city: this.customerCity,
        state: this.customerState,
      });
      ['customerName','customerPhone','customerCep','customerStreet','customerNumber',
       'customerComplement','customerNeighborhood','customerCity','customerState']
        .forEach(k => this.$watch(k, persistCustomer));
      try {
        const [zones, master] = await Promise.all([
          fetch('/api/delivery-zones').then(r => r.json()),
          fetch('/api/neighborhoods').then(r => r.json()),
        ]);
        this.deliveryZones = zones;
        this.neighborhoodsMaster = Array.isArray(master) ? master : [];
        if (this.customerNeighborhood && !this.allNeighborhoods.includes(this.customerNeighborhood)) {
          this.customerNeighborhoodIsOther = true;
        }
      } catch {}
      const resetEdge = () => {
        if (!this.availableEdgeIds.includes(Number(this.selectedEdgeId))) {
          this.selectedEdgeId = null;
        }
      };
      this.$watch('selectedSize', resetEdge);
      this.$watch('halfItem', resetEdge);
      this.$watch('isHalfHalf', () => { this.selectedEdgeId = null; });
    },

    // ── Getters ─────────────────────────────
    get categoryKeys()  { return Object.keys(this.menu); },
    get currentCat()    { return this.menu[this.activeCategory] || { items: [] }; },
    get currentHasSizes() { return Array.isArray(this.currentCat.sizes) && this.currentCat.sizes.length > 0; },
    get filteredItems() {
      const q = this.searchQuery.toLowerCase();
      return (this.currentCat.items || []).filter(i =>
        i.name.toLowerCase().includes(q) || (i.description || '').toLowerCase().includes(q)
      );
    },
    get cartCount() { return this.cart.reduce((s, i) => s + i.qty, 0); },
    get cartSubtotal() { return this.cart.reduce((s, i) => s + i.price * i.qty, 0); },
    get deliveryFee() {
      if (this.cartSubtotal <= 0) return 0;
      const n = (this.customerNeighborhood || '').trim().toLowerCase();
      if (n && this.deliveryZones.length > 0) {
        const zone = this.deliveryZones.find(z =>
          (z.neighborhoods || []).some(nb => nb.toLowerCase() === n)
        );
        if (zone) {
          const freeMin = Number(zone.free_delivery_min || 0);
          if (freeMin > 0 && this.cartSubtotal >= freeMin) return 0;
          return Number(zone.fee || 0);
        }
      }
      if (this.freeDeliveryMin > 0 && this.cartSubtotal >= this.freeDeliveryMin) return 0;
      return this.deliveryFeeRaw;
    },
    get cartTotal() { return this.cartSubtotal + this.deliveryFee; },
    get hasActiveZones() {
      return this.deliveryZones.some(z => z.active && (z.neighborhoods || []).length > 0);
    },
    get isNeighborhoodInZone() {
      if (!this.customerNeighborhood) return false;
      const n = this.customerNeighborhood.toLowerCase();
      return this.deliveryZones.some(z =>
        (z.neighborhoods || []).some(nb => nb.toLowerCase() === n)
      );
    },
    get allNeighborhoods() {
      if (this.neighborhoodsMaster.length > 0) return this.neighborhoodsMaster;
      const seen = new Set();
      for (const z of this.deliveryZones) {
        for (const nb of (z.neighborhoods || [])) seen.add(nb);
      }
      return [...seen].sort((a, b) => a.localeCompare(b, 'pt-BR'));
    },

    selectedCatObj() { return this.menu[this.selectedCat] || null; },
    selectedHasSizes() {
      const c = this.selectedCatObj();
      return !!(c && Array.isArray(c.sizes) && c.sizes.length > 0);
    },
    get selectedSizes() {
      const c = this.selectedCatObj();
      return c && Array.isArray(c.sizes) ? c.sizes : [];
    },
    get selectedSizeObj() {
      if (!this.selectedHasSizes()) return null;
      return this.selectedSizes.find(s => s.key === this.selectedSize) || null;
    },
    get selectedAllowsHalf() {
      const s = this.selectedSizeObj;
      return !!(s && s.allow_half);
    },
    get availableEdgeIds() {
      if (!this.selectedItem || !this.selectedHasSizes() || !this.selectedSizeObj) return [];
      const sizeId = this.selectedSizeObj.id;
      const primary = (this.edgesByProduct[String(this.selectedItem.id)] || {})[sizeId] || [];
      if (!this.isHalfHalf || !this.halfItem) return primary;
      const secondary = (this.edgesByProduct[String(this.halfItem.id)] || {})[sizeId] || [];
      const set = new Set(secondary);
      return primary.filter(id => set.has(id));
    },
    get availableEdges() {
      return this.availableEdgeIds
        .map(id => this.edgesById[id])
        .filter(Boolean);
    },
    get selectedEdgeObj() {
      if (!this.selectedEdgeId) return null;
      return this.edgesById[this.selectedEdgeId] || null;
    },
    get unitPrice() {
      if (!this.selectedItem) return 0;
      let price = 0;
      if (this.selectedHasSizes() && this.selectedItem.basePrice > 0) {
        const mult = this.selectedSizeObj?.multiplier || 1;
        if (this.isHalfHalf && this.halfItem)
          price = Math.max(this.selectedItem.basePrice, this.halfItem.basePrice) * mult;
        else
          price = this.selectedItem.basePrice * mult;
        if (this.selectedEdgeObj) price += Number(this.selectedEdgeObj.extra_price || 0);
      } else {
        price = this.selectedItem.price?.unit || 0;
      }
      return price;
    },
    get filteredHalfPizzas() {
      if (!this.selectedItem) return [];
      const q = this.searchHalf.toLowerCase();
      return (this.selectedCatObj()?.items || []).filter(p =>
        p.id !== this.selectedItem?.id &&
        (p.name.toLowerCase().includes(q) || !q)
      );
    },
    get canAddToCart() {
      if (this.selectedHasSizes() && this.isHalfHalf && !this.halfItem) return false;
      return true;
    },
    get canCheckout() {
      return this.customerName.trim().length > 2 &&
             this.customerPhone.replace(/\D/g, '').length >= 10 &&
             this.customerCep.replace(/\D/g, '').length === 8 &&
             this.customerStreet.trim().length > 0 &&
             this.customerNumber.trim().length > 0 &&
             this.customerNeighborhood.trim().length > 0 &&
             this.customerCity.trim().length > 0 &&
             this.customerState.trim().length === 2;
    },

    // ── Methods ─────────────────────────────
    setCategory(key) {
      this.activeCategory = key;
      this.searchQuery = '';
    },

    openProduct(item, catKey) {
      this.selectedItem = item;
      this.selectedCat  = catKey;
      this.isHalfHalf   = false;
      this.halfItem     = null;
      this.searchHalf   = '';
      this.qty          = 1;
      this.selectedEdgeId = null;
      const sizes = this.menu[catKey]?.sizes;
      this.selectedSize = sizes && sizes.length ? sizes[0].key : null;
    },

    addToCart() {
      let name = this.isHalfHalf && this.halfItem
        ? `${this.selectedItem.name} / ${this.halfItem.name}`
        : this.selectedItem.name;
      if (this.selectedEdgeObj) name = `${name} (borda ${this.selectedEdgeObj.name})`;
      const entry = {
        id:    `${this.selectedItem.id}-${this.selectedSize || 'un'}-${this.halfItem?.id || ''}-${this.selectedEdgeId || ''}-${Date.now()}`,
        product_id:      Number(this.selectedItem.id),
        half_product_id: this.halfItem ? Number(this.halfItem.id) : null,
        size_key:        this.selectedSize || null,
        edge_id:         this.selectedEdgeId ? Number(this.selectedEdgeId) : null,
        edge_name:       this.selectedEdgeObj?.name || null,
        name,
        size:  this.selectedSizeObj?.label || null,
        price: this.unitPrice,
        qty:   this.qty,
        image: this.selectedItem.image,
        image_url: this.selectedItem.image_url || null,
      };
      this.cart.push(entry);
      this.selectedItem = null;
    },

    updateQty(id, delta) {
      const item = this.cart.find(i => i.id === id);
      if (!item) return;
      item.qty += delta;
      if (item.qty <= 0) this.cart = this.cart.filter(i => i.id !== id);
    },

    removeFromCart(id) {
      this.cart = this.cart.filter(i => i.id !== id);
    },

    async confirmCheckout() {
      if (this._submitting) return;
      this._submitting = true;
      const items = this.cart.map(c => ({
        product_id: c.product_id,
        qty: c.qty,
        size_key: c.size_key || null,
        half_product_id: c.half_product_id || null,
        edge_id: c.edge_id || null,
      }));
      try {
        const res = await fetch('/checkout', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            customer: { name: this.customerName, phone: this.customerPhone },
            address: {
              cep: this.customerCep.replace(/\D/g, ''),
              street: this.customerStreet,
              number: this.customerNumber,
              complement: this.customerComplement || null,
              neighborhood: this.customerNeighborhood,
              city: this.customerCity,
              state: this.customerState.toUpperCase(),
            },
            items,
          }),
        });
        if (!res.ok) {
          let detail = '';
          try {
            const data = await res.json();
            detail = data.detail || JSON.stringify(data);
          } catch { detail = await res.text(); }
          await this.showAlert(detail || 'Falha desconhecida ao processar o pedido.', 'Erro ao finalizar');
          return;
        }
        const data = await res.json();
        this.cart         = [];
        _clearStorage(STORAGE_KEYS.cart);
        this.showCheckout = false;
        if (data.init_point) {
          window.location.href = data.init_point;
        } else {
          window.location.href = `/pedido/confirmado?order_id=${data.order_id}`;
        }
      } finally {
        this._submitting = false;
      }
    },

    formatPhone(e) {
      let v = e.target.value.replace(/\D/g, '').slice(0, 11);
      if      (v.length <= 2) this.customerPhone = v;
      else if (v.length <= 7) this.customerPhone = `(${v.slice(0,2)}) ${v.slice(2)}`;
      else                    this.customerPhone = `(${v.slice(0,2)}) ${v.slice(2,7)}-${v.slice(7)}`;
    },

    formatCep(e) {
      const digits = e.target.value.replace(/\D/g, '').slice(0, 8);
      this.customerCep = digits;
      if (digits.length === 8) this.fillCep();
    },

    async fillCep() {
      const cep = this.customerCep.replace(/\D/g, '');
      if (cep.length !== 8) return;
      this.cepLoading = true;
      try {
        const res = await fetch(`https://viacep.com.br/ws/${cep}/json/`);
        const d = await res.json();
        if (d.erro) return;
        if (d.logradouro) this.customerStreet = d.logradouro;
        if (d.bairro) {
          const canonical = this.allNeighborhoods.find(nb => nb.toLowerCase() === d.bairro.toLowerCase());
          if (canonical) {
            this.customerNeighborhoodIsOther = false;
            this.customerNeighborhood = canonical;
          } else {
            this.customerNeighborhoodIsOther = true;
            this.customerNeighborhood = d.bairro;
          }
        }
        if (d.localidade) this.customerCity = d.localidade;
        if (d.uf)         this.customerState = d.uf;
      } catch {} finally { this.cepLoading = false; }
    },

    // ── Helpers ─────────────────────────────
    imageUrl(item) {
      return item && item.image_url ? item.image_url : null;
    },
    imageEmoji(key) {
      if (!key) return '🍽️';
      if (key.startsWith('pizza'))  return '🍕';
      if (key.startsWith('esfiha')) return '🫓';
      if (key.startsWith('combo'))  return '🎁';
      if (key.startsWith('bebida')) return '🥤';
      return '🍽️';
    },
    imageBg(key) { return (this.palettes[key] || {}).bg || '#C8151B'; },

    displayPrice(item, catKey) {
      const cat = this.menu[catKey];
      if (cat && Array.isArray(cat.sizes) && cat.sizes.length > 0 && item.basePrice > 0)
        return `A partir de R$ ${item.basePrice.toFixed(2).replace('.', ',')}`;
      return `R$ ${(item.price?.unit || 0).toFixed(2).replace('.', ',')}`;
    },
    fmt(v) { return `R$ ${(v || 0).toFixed(2).replace('.', ',')}`; },
  };
}

// ═══════════════════════════════════════════════════════════
//  CONFIRM PURCHASE — wires support button (server renders order data)
// ═══════════════════════════════════════════════════════════
document.addEventListener('DOMContentLoaded', () => {
  const waBtn = document.getElementById('whatsapp-btn');
  if (!waBtn) return;
  const orderId = waBtn.dataset.orderId || '';
  const rawPhone = waBtn.dataset.whatsapp || '';
  if (!rawPhone) { waBtn.style.display = 'none'; return; }
  const digits = rawPhone.replace(/\D/g, '');
  const SUPPORT_PHONE = digits.startsWith('55') ? digits : `55${digits}`;
  const msg = encodeURIComponent(`Olá, tive um problema com meu pedido #${orderId}`);
  waBtn.href = `https://wa.me/${SUPPORT_PHONE}?text=${msg}`;
});
