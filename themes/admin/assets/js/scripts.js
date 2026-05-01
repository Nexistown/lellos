function admin() {
  return {
    page: 'dashboard',
    selectedOrder: null,
    productModal: false,
    editingProduct: {},
    orderFilter: 'todos',
    orderSearch: '',
    productCategory: 'todos',
    productSearch: '',
    currentTime: '',

    get pageTitle() {
      return { dashboard: 'Dashboard', pedidos: 'Pedidos', produtos: 'Produtos', relatorios: 'Relatórios', config: 'Configurações' }[this.page] || '';
    },
    get pendingCount() {
      return this.orders.filter(o => o.status === 'preparo' || o.status === 'aguardando').length;
    },
    get filteredOrders() {
      let list = this.orders;
      if (this.orderFilter !== 'todos') list = list.filter(o => o.status === this.orderFilter);
      if (this.orderSearch) {
        const q = this.orderSearch.toLowerCase();
        list = list.filter(o => o.client.toLowerCase().includes(q) || String(o.id).includes(q));
      }
      return list;
    },
    get filteredProducts() {
      let list = this.products;
      if (this.productCategory !== 'todos') list = list.filter(p => p.category.toLowerCase() === this.productCategory.toLowerCase().replace(/s$/, '') || p.category.toLowerCase() === this.productCategory.toLowerCase());
      if (this.productSearch) {
        const q = this.productSearch.toLowerCase();
        list = list.filter(p => p.name.toLowerCase().includes(q));
      }
      return list;
    },
    get recentOrders() { return this.orders.slice(0, 6); },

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

    orders: [
      { id: 1042, client: 'Maria Silva',    phone: '(11) 98765-4321', items: '1 Combo Família + 2 Cokes', total: 'R$ 131,90', status: 'preparo',   time: '19:43', orderItems: [{ name:'Combo Família', qty:1, unit:'R$ 119,90', sub:'R$ 119,90'},{ name:'Coca-Cola 2L', qty:2, unit:'R$ 14,00', sub:'R$ 28,00'}] },
      { id: 1041, client: 'João Pereira',   phone: '(11) 91234-5678', items: '2 Pizzas G + 1 Suco',      total: 'R$ 97,00',  status: 'entrega',   time: '19:31', orderItems: [{ name:'Pizza Margherita G', qty:1, unit:'R$ 59,50', sub:'R$ 59,50'},{ name:'Pizza Calabresa G', qty:1, unit:'R$ 64,60', sub:'R$ 64,60'},{ name:'Suco Laranja', qty:1, unit:'R$ 10,00', sub:'R$ 10,00'}] },
      { id: 1040, client: 'Ana Costa',      phone: '(11) 97654-3210', items: '10 Esfihas',               total: 'R$ 65,00',  status: 'pago',      time: '19:20', orderItems: [{ name:'Mix de Esfihas x10', qty:1, unit:'R$ 65,00', sub:'R$ 65,00'}] },
      { id: 1039, client: 'Carlos Mendes',  phone: '(11) 93456-7890', items: '1 Pizza GG + bebidas',     total: 'R$ 89,50',  status: 'entregue',  time: '18:55', orderItems: [{ name:'Pizza 4 Queijos GG', qty:1, unit:'R$ 92,40', sub:'R$ 92,40'},{ name:'Guaraná 2L', qty:1, unit:'R$ 14,00', sub:'R$ 14,00'}] },
      { id: 1038, client: 'Beatriz Rocha',  phone: '(11) 95678-1234', items: 'Combo Casal',              total: 'R$ 79,90',  status: 'aguardando',time: '18:40', orderItems: [{ name:'Combo Casal', qty:1, unit:'R$ 79,90', sub:'R$ 79,90'}] },
      { id: 1037, client: 'Pedro Alves',    phone: '(11) 94321-8765', items: '3 Esfihas + 1 Suco',      total: 'R$ 29,50',  status: 'cancelado', time: '18:12', orderItems: [{ name:'Esfiha de Carne', qty:3, unit:'R$ 6,50', sub:'R$ 19,50'},{ name:'Suco Maracujá', qty:1, unit:'R$ 11,00', sub:'R$ 11,00'}] },
      { id: 1036, client: 'Larissa Souza',  phone: '(11) 96789-0123', items: '1 Pizza M Frango',        total: 'R$ 54,00',  status: 'entregue',  time: '17:58', orderItems: [{ name:'Pizza Frango M', qty:1, unit:'R$ 54,00', sub:'R$ 54,00'}] },
      { id: 1035, client: 'Rodrigo Lima',   phone: '(11) 92345-6789', items: '20 Esfihas + Cerveja',    total: 'R$ 115,90', status: 'entregue',  time: '17:30', orderItems: [{ name:'Combo Esfiha 20un', qty:1, unit:'R$ 99,90', sub:'R$ 99,90'},{ name:'Cerveja Heineken', qty:1, unit:'R$ 16,00', sub:'R$ 16,00'}] },
    ],

    products: [
      { id:'p1', name:'Esfiha de Carne',       category:'Esfihas', priceLabel:'R$ 6,00',  image:'esfiha-carne',   active:true,  popular:false },
      { id:'p2', name:'Esfiha de Frango',       category:'Esfihas', priceLabel:'R$ 6,50',  image:'esfiha-frango',  active:true,  popular:false },
      { id:'p3', name:'Esfiha de Queijo',       category:'Esfihas', priceLabel:'R$ 5,50',  image:'esfiha-queijo',  active:true,  popular:false },
      { id:'p4', name:'Margherita',             category:'Pizzas',  priceLabel:'a partir de R$ 35,00', image:'pizza-margherita', active:true, popular:true },
      { id:'p5', name:'Calabresa',              category:'Pizzas',  priceLabel:'a partir de R$ 38,00', image:'pizza-calabresa',  active:true, popular:true },
      { id:'p6', name:'Frango c/ Catupiry',     category:'Pizzas',  priceLabel:'a partir de R$ 40,00', image:'pizza-frango',     active:true, popular:true },
      { id:'p7', name:'4 Queijos',              category:'Pizzas',  priceLabel:'a partir de R$ 44,00', image:'pizza-queijos',    active:true, popular:false },
      { id:'p8', name:'Combo Família',          category:'Combos',  priceLabel:'R$ 119,90', image:'combo-familia',  active:true,  popular:true  },
      { id:'p9', name:'Combo Casal',            category:'Combos',  priceLabel:'R$ 79,90',  image:'combo-casal',    active:true,  popular:true  },
      { id:'p10',name:'Coca-Cola 2L',           category:'Bebidas', priceLabel:'R$ 14,00',  image:'bebida-refrigerante', active:true, popular:false },
      { id:'p11',name:'Pizza Pepperoni',        category:'Pizzas',  priceLabel:'a partir de R$ 46,00', image:'pizza-pepperoni', active:false, popular:false },
      { id:'p12',name:'Suco de Laranja 500ml',  category:'Bebidas', priceLabel:'R$ 10,00',  image:'bebida-suco',    active:true,  popular:false },
    ],

    weekData: [
      { day:'Seg', val:'1.2k', pct:60,  today:false },
      { day:'Ter', val:'980',  pct:49,  today:false },
      { day:'Qua', val:'1.5k', pct:75,  today:false },
      { day:'Qui', val:'1.1k', pct:55,  today:false },
      { day:'Sex', val:'2.0k', pct:100, today:false },
      { day:'Sáb', val:'1.8k', pct:90,  today:false },
      { day:'Dom', val:'1.8k', pct:92,  today:true  },
    ],
    weekdayData: [
      { day:'Seg', val:68,  pct:55 }, { day:'Ter', val:52, pct:42 },
      { day:'Qua', val:61,  pct:49 }, { day:'Qui', val:74, pct:60 },
      { day:'Sex', val:124, pct:100}, { day:'Sáb', val:118,pct:95 },
      { day:'Dom', val:115, pct:93 },
    ],
    salesByCategory: [
      { name:'Pizzas',  pct:48, value:'R$ 18.442', color:'#C8151B' },
      { name:'Combos',  pct:28, value:'R$ 10.758', color:'#E67E22' },
      { name:'Esfihas', pct:16, value:'R$ 6.147',  color:'#2980B9' },
      { name:'Bebidas', pct:8,  value:'R$ 3.074',  color:'#27AE60' },
    ],
    topProducts: [
      { name:'Combo Família',         qty:142, revenue:'R$ 17.028' },
      { name:'Pizza Margherita G',    qty:98,  revenue:'R$ 5.831'  },
      { name:'Frango c/ Catupiry M',  qty:87,  revenue:'R$ 4.698'  },
      { name:'Combo Casal',           qty:76,  revenue:'R$ 6.072'  },
      { name:'Esfiha de Carne',       qty:384, revenue:'R$ 2.304'  },
    ],

    config: {
      mpUrl: 'https://www.mercadopago.com.br/checkout/v1/redirect?pref_id=SEU_ID_AQUI',
      banner: '🛵 Entrega grátis acima de R$ 60,00',
      freeDeliveryMin: 60,
      deliveryFee: 0,
      deliveryTime: '40-60',
      whatsapp: '(11) 99999-9999',
      instagram: '@lellos.pizzaria',
      hours: [
        { day:'Segunda-feira',  open:true,  from:'18:00', to:'23:00' },
        { day:'Terça-feira',    open:true,  from:'18:00', to:'23:00' },
        { day:'Quarta-feira',   open:true,  from:'18:00', to:'23:00' },
        { day:'Quinta-feira',   open:true,  from:'18:00', to:'23:00' },
        { day:'Sexta-feira',    open:true,  from:'18:00', to:'00:00' },
        { day:'Sábado',         open:true,  from:'17:00', to:'00:00' },
        { day:'Domingo',        open:true,  from:'17:00', to:'23:00' },
      ],
    },

    statusClass(s) {
      return { aguardando:'s-aguardando', pago:'s-pago', preparo:'s-preparo', entrega:'s-entrega', entregue:'s-entregue', cancelado:'s-cancelado' }[s] || '';
    },
    statusHtml(s) {
      const labels = { aguardando:'Aguardando', pago:'Pago', preparo:'Em preparo', entrega:'Em entrega', entregue:'Entregue', cancelado:'Cancelado' };
      return `<span class="status-dot"></span>${labels[s] || s}`;
    },
    updateOrderStatus(order) { /* hook para backend */ },

    openOrder(order) { this.selectedOrder = { ...order }; },

    openNewProduct() {
      this.editingProduct = { id: null, name:'', category:'Esfihas', price:'', description:'', active:true };
      this.productModal = true;
    },
    editProduct(p) {
      this.editingProduct = { ...p };
      this.productModal = true;
    },
    saveProduct() {
      if (this.editingProduct.id) {
        const idx = this.products.findIndex(p => p.id === this.editingProduct.id);
        if (idx > -1) this.products[idx] = { ...this.editingProduct };
      } else {
        this.products.push({ ...this.editingProduct, id: 'new-' + Date.now(), priceLabel: 'R$ ' + Number(this.editingProduct.price).toFixed(2).replace('.',',') });
      }
      this.productModal = false;
    },
    deleteProduct(id) {
      if (confirm('Excluir este produto?')) this.products = this.products.filter(p => p.id !== id);
    },

    imageBg(key) { return (IMAGE_PALETTES[key] || {}).bg || '#C8151B'; },
    imageEmoji(key) {
      if (!key) return '🍽️';
      if (key.startsWith('pizza'))  return '🍕';
      if (key.startsWith('esfiha')) return '🫓';
      if (key.startsWith('combo'))  return '🎁';
      if (key.startsWith('bebida')) return '🥤';
      return '🍽️';
    },

    init() {
      const tick = () => {
        const now = new Date();
        this.currentTime = now.toLocaleTimeString('pt-BR', { hour:'2-digit', minute:'2-digit' });
      };
      tick(); setInterval(tick, 30000);
    },

    // toasts
    toasts: [],
    showToast({ type, icon, title, message, duration = 4000 }) {
      const id = Date.now();
      this.toasts.push({ id, type, icon, title, message, duration });
      setTimeout(() => this.removeToast(id), duration);
    },
    removeToast(id) {
      this.toasts = this.toasts.filter(t => t.id !== id);
    },
  };
}
