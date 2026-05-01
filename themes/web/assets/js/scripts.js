// ═══════════════════════════════════════════════════════════
//  CATALOG — Alpine app()
// ═══════════════════════════════════════════════════════════
function app() {
  return {
    // ── State ──────────────────────────────
    activeCategory: 'esfihas',
    searchQuery:    '',
    cart:           [],
    selectedItem:   null,
    selectedCat:    null,
    showCart:       false,
    showCheckout:   false,

    // modal state
    selectedSize: 'm',
    isHalfHalf:   false,
    halfItem:     null,
    searchHalf:   '',
    qty:          1,

    // checkout
    customerName:  '',
    customerPhone: '',
    mercadoPagoUrl: 'https://www.mercadopago.com.br/checkout/v1/redirect?pref_id=SEU_ID_AQUI',

    // ── Getters ─────────────────────────────
    get categoryKeys()  { return Object.keys(MENU_DATA); },
    get currentCat()    { return MENU_DATA[this.activeCategory]; },
    get filteredItems() {
      const q = this.searchQuery.toLowerCase();
      return this.currentCat.items.filter(i =>
        i.name.toLowerCase().includes(q) || i.description.toLowerCase().includes(q)
      );
    },
    get cartCount() { return this.cart.reduce((s, i) => s + i.qty, 0); },
    get cartTotal() { return this.cart.reduce((s, i) => s + i.price * i.qty, 0); },

    get selectedSizeObj() {
      if (this.selectedCat !== 'pizzas') return null;
      return MENU_DATA.pizzas.sizes.find(s => s.key === this.selectedSize);
    },
    get unitPrice() {
      if (!this.selectedItem) return 0;
      if (this.selectedCat === 'pizzas') {
        const mult = this.selectedSizeObj?.multiplier || 1;
        if (this.isHalfHalf && this.halfItem)
          return Math.max(this.selectedItem.basePrice, this.halfItem.basePrice) * mult;
        return this.selectedItem.basePrice * mult;
      }
      return this.selectedItem.price?.unit || 0;
    },
    get filteredHalfPizzas() {
      if (!this.selectedItem) return [];
      const q = this.searchHalf.toLowerCase();
      return MENU_DATA.pizzas.items.filter(p =>
        p.id !== this.selectedItem?.id &&
        (p.name.toLowerCase().includes(q) || !q)
      );
    },
    get canAddToCart() {
      if (this.selectedCat === 'pizzas' && this.isHalfHalf && !this.halfItem) return false;
      return true;
    },
    get canCheckout() {
      return this.customerName.trim().length > 2 &&
             this.customerPhone.replace(/\D/g, '').length >= 10;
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
      this.selectedSize = catKey === 'pizzas' ? 'm' : null;
    },

    addToCart() {
      const name = this.isHalfHalf && this.halfItem
        ? `${this.selectedItem.name} / ${this.halfItem.name}`
        : this.selectedItem.name;
      const entry = {
        id:    `${this.selectedItem.id}-${this.selectedSize || 'un'}-${Date.now()}`,
        name,
        size:  this.selectedSizeObj?.label || null,
        price: this.unitPrice,
        qty:   this.qty,
        image: this.selectedItem.image,
      };
      const existing = this.cart.find(i => i.id === entry.id);
      if (existing) existing.qty += entry.qty;
      else this.cart.push(entry);
      this.selectedItem = null;
    },

    updateQty(id, delta) {
      const item = this.cart.find(i => i.id === id);
      if (!item) return;
      item.qty += delta;
      if (item.qty <= 0) this.cart = this.cart.filter(i => i.id !== id);
    },

    confirmCheckout() {
      const orderId = Math.floor(1000 + Math.random() * 9000);

      const baseUrl   = window.location.origin + '/';
      const returnUrl = `${baseUrl}pedido/confirmado`
        + `?order_id=${orderId}`
        + `&name=${encodeURIComponent(this.customerName)}`
        + `&phone=${encodeURIComponent(this.customerPhone.replace(/\D/g, ''))}`;

      const mpUrl = this.mercadoPagoUrl + '&back_urls[success]=' + encodeURIComponent(returnUrl);

      window.open(mpUrl, '_blank');

      this.cart         = [];
      this.showCheckout = false;
      this.customerName = '';
      this.customerPhone= '';
    },

    formatPhone(e) {
      let v = e.target.value.replace(/\D/g, '').slice(0, 11);
      if      (v.length <= 2) this.customerPhone = v;
      else if (v.length <= 7) this.customerPhone = `(${v.slice(0,2)}) ${v.slice(2)}`;
      else                    this.customerPhone = `(${v.slice(0,2)}) ${v.slice(2,7)}-${v.slice(7)}`;
    },

    // ── Helpers ─────────────────────────────
    imageEmoji(key) {
      if (!key) return '🍽️';
      if (key.startsWith('pizza'))  return '🍕';
      if (key.startsWith('esfiha')) return '🫓';
      if (key.startsWith('combo'))  return '🎁';
      if (key.startsWith('bebida')) return '🥤';
      return '🍽️';
    },
    imageBg(key) { return (IMAGE_PALETTES[key] || {}).bg || '#C8151B'; },

    displayPrice(item, catKey) {
      if (catKey === 'pizzas')
        return `A partir de R$ ${item.basePrice.toFixed(2).replace('.', ',')}`;
      return `R$ ${item.price?.unit.toFixed(2).replace('.', ',')}`;
    },
    fmt(v) { return `R$ ${(v || 0).toFixed(2).replace('.', ',')}`; },
  };
}

// ═══════════════════════════════════════════════════════════
//  CONFIRM PURCHASE — DOM script (no Alpine)
// ═══════════════════════════════════════════════════════════
document.addEventListener('DOMContentLoaded', () => {
  const orderNumberEl = document.getElementById('order-number');
  if (!orderNumberEl) return;

  const params  = new URLSearchParams(window.location.search);
  const orderId = params.get('order_id') || Math.floor(1000 + Math.random() * 9000);
  const name    = params.get('name')     || 'Cliente';
  const phone   = params.get('phone')    || '';

  function maskPhone(p) {
    const d = p.replace(/\D/g, '');
    if (d.length < 8) return p;
    const vis    = d.slice(0, d.length - 4);
    const ddd    = vis.slice(0, 2);
    const prefix = vis.slice(2);
    return `(${ddd}) ${prefix}****`;
  }

  orderNumberEl.textContent = '#' + orderId;
  document.getElementById('customer-name').textContent  = name;
  document.getElementById('customer-phone').textContent = phone ? maskPhone(phone) : '';

  const SUPPORT_PHONE = '5586999999999';
  const msg = encodeURIComponent(`Olá, tive um problema com meu pedido #${orderId}`);
  const waBtn = document.getElementById('whatsapp-btn');
  if (waBtn) waBtn.href = `https://wa.me/${SUPPORT_PHONE}?text=${msg}`;
});
