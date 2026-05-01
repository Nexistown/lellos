const MENU_DATA = {
  esfihas: {
    label: "Esfihas",
    icon: "🫓",
    items: [
      { id: "e1", name: "Esfiha de Carne", description: "Carne moída temperada com cebola, tomate e especiarias", price: { unit: 6.0 }, image: "esfiha-carne" },
      { id: "e2", name: "Esfiha de Frango", description: "Frango desfiado com catupiry e temperos especiais", price: { unit: 6.5 }, image: "esfiha-frango" },
      { id: "e3", name: "Esfiha de Queijo", description: "Mussarela derretida com orégano", price: { unit: 5.5 }, image: "esfiha-queijo" },
      { id: "e4", name: "Esfiha de Calabresa", description: "Calabresa fatiada com cebola caramelizada", price: { unit: 6.5 }, image: "esfiha-calabresa" },
      { id: "e5", name: "Esfiha de Atum", description: "Atum com cream cheese e cebolinha", price: { unit: 7.0 }, image: "esfiha-atum" },
      { id: "e6", name: "Esfiha de Palmito", description: "Palmito pupunha com catupiry e azeitonas", price: { unit: 7.0 }, image: "esfiha-palmito" },
      { id: "e7", name: "Esfiha de Bacon", description: "Bacon crocante com queijo e cebola", price: { unit: 7.5 }, image: "esfiha-bacon" },
      { id: "e8", name: "Esfiha de Ricota", description: "Ricota temperada com ervas finas e tomate seco", price: { unit: 6.5 }, image: "esfiha-ricota" },
      { id: "e9", name: "Esfiha de Chocolate", description: "Recheio de chocolate ao leite com granulado", price: { unit: 6.0 }, image: "esfiha-doce" },
      { id: "e10", name: "Esfiha Banana c/ Canela", description: "Banana com canela e leite condensado", price: { unit: 6.0 }, image: "esfiha-doce" },
      { id: "e11", name: "Esfiha de Strogonoff", description: "Strogonoff de frango cremoso com batata palha", price: { unit: 7.5 }, image: "esfiha-frango" },
      { id: "e12", name: "Esfiha Portuguesa", description: "Presunto, ovos, azeitona e queijo", price: { unit: 7.0 }, image: "esfiha-carne" },
    ]
  },
  pizzas: {
    label: "Pizzas",
    icon: "🍕",
    sizes: [
      { key: "p", label: "P (4 fatias)", multiplier: 1 },
      { key: "m", label: "M (6 fatias)", multiplier: 1.35 },
      { key: "g", label: "G (8 fatias)", multiplier: 1.7 },
      { key: "gg", label: "GG (12 fatias)", multiplier: 2.1 },
    ],
    items: [
      { id: "p1", name: "Margherita", description: "Molho de tomate, mussarela, manjericão fresco", basePrice: 35.0, image: "pizza-margherita", popular: true },
      { id: "p2", name: "Calabresa", description: "Calabresa fatiada, cebola, mussarela e orégano", basePrice: 38.0, image: "pizza-calabresa", popular: true },
      { id: "p3", name: "Frango c/ Catupiry", description: "Frango desfiado, catupiry e milho", basePrice: 40.0, image: "pizza-frango", popular: true },
      { id: "p4", name: "Portuguesa", description: "Presunto, ovo, cebola, azeitona, pimentão e mussarela", basePrice: 42.0, image: "pizza-portuguesa" },
      { id: "p5", name: "4 Queijos", description: "Mussarela, provolone, gorgonzola e parmesão", basePrice: 44.0, image: "pizza-queijos" },
      { id: "p6", name: "Pepperoni", description: "Pepperoni importado com mussarela e molho especial", basePrice: 46.0, image: "pizza-pepperoni" },
      { id: "p7", name: "Brócolis c/ Bacon", description: "Brócolis, bacon e mussarela gratinados", basePrice: 42.0, image: "pizza-brocolis" },
      { id: "p8", name: "Atum", description: "Atum, cebola, tomate e mussarela", basePrice: 40.0, image: "pizza-atum" },
      { id: "p9", name: "Veggie", description: "Abobrinha, pimentão, cogumelo, tomate e ricota", basePrice: 40.0, image: "pizza-veggie" },
      { id: "p10", name: "Chocolate c/ Morango", description: "Nutella, morango fresco e leite condensado", basePrice: 42.0, image: "pizza-doce" },
      { id: "p11", name: "Romeo e Julieta", description: "Goiabada com queijo minas e coco ralado", basePrice: 40.0, image: "pizza-doce" },
      { id: "p12", name: "Frango c/ Requeijão", description: "Frango, requeijão e tomate seco", basePrice: 41.0, image: "pizza-frango" },
    ]
  },
  combos: {
    label: "Combos",
    icon: "🎁",
    items: [
      { id: "c1", name: "Combo Família", description: "1 Pizza GG + 10 Esfihas + 2 Refrigerantes 2L", price: { unit: 119.9 }, image: "combo-familia", popular: true },
      { id: "c2", name: "Combo Casal", description: "1 Pizza G + 6 Esfihas + 1 Refrigerante 2L", price: { unit: 79.9 }, image: "combo-casal", popular: true },
      { id: "c3", name: "Combo Esfiha 10un", description: "10 Esfihas à sua escolha", price: { unit: 54.9 }, image: "combo-esfihas" },
      { id: "c4", name: "Combo Esfiha 20un", description: "20 Esfihas à sua escolha com molho especial", price: { unit: 99.9 }, image: "combo-esfihas" },
      { id: "c5", name: "Combo Lanche", description: "1 Pizza M + 4 Esfihas + 1 Suco", price: { unit: 59.9 }, image: "combo-casal" },
      { id: "c6", name: "Combo Doce", description: "1 Pizza doce M + 6 Esfihas doces", price: { unit: 64.9 }, image: "combo-doce" },
    ]
  },
  bebidas: {
    label: "Bebidas",
    icon: "🥤",
    items: [
      { id: "b1", name: "Coca-Cola 350ml", description: "Lata gelada", price: { unit: 6.0 }, image: "bebida-refrigerante" },
      { id: "b2", name: "Coca-Cola 2L", description: "Garrafa", price: { unit: 14.0 }, image: "bebida-refrigerante" },
      { id: "b3", name: "Guaraná Antarctica 350ml", description: "Lata gelada", price: { unit: 6.0 }, image: "bebida-refrigerante" },
      { id: "b4", name: "Guaraná Antarctica 2L", description: "Garrafa", price: { unit: 14.0 }, image: "bebida-refrigerante" },
      { id: "b5", name: "Suco de Laranja 500ml", description: "Suco natural feito na hora", price: { unit: 10.0 }, image: "bebida-suco" },
      { id: "b6", name: "Suco de Maracujá 500ml", description: "Maracujá cremoso com leite condensado", price: { unit: 11.0 }, image: "bebida-suco" },
      { id: "b7", name: "Água Mineral 500ml", description: "Gelada com ou sem gás", price: { unit: 4.0 }, image: "bebida-agua" },
      { id: "b8", name: "Cerveja Heineken 600ml", description: "Garrafa long neck gelada", price: { unit: 16.0 }, image: "bebida-cerveja" },
    ]
  }
};

// Placeholder colors per image type
const IMAGE_PALETTES = {
  "esfiha-carne":      { bg: "#8B4513", fg: "#D2691E", label: "Esfiha de Carne" },
  "esfiha-frango":     { bg: "#B8860B", fg: "#FFD700", label: "Esfiha de Frango" },
  "esfiha-queijo":     { bg: "#DAA520", fg: "#FFF8DC", label: "Esfiha de Queijo" },
  "esfiha-calabresa":  { bg: "#8B0000", fg: "#DC143C", label: "Esfiha de Calabresa" },
  "esfiha-atum":       { bg: "#4682B4", fg: "#87CEEB", label: "Esfiha de Atum" },
  "esfiha-palmito":    { bg: "#228B22", fg: "#90EE90", label: "Esfiha de Palmito" },
  "esfiha-bacon":      { bg: "#A0522D", fg: "#CD853F", label: "Esfiha de Bacon" },
  "esfiha-ricota":     { bg: "#708090", fg: "#B0C4DE", label: "Esfiha de Ricota" },
  "esfiha-doce":       { bg: "#6B3A2A", fg: "#D2691E", label: "Esfiha Doce" },
  "pizza-margherita":  { bg: "#C8151B", fg: "#FF6B6B", label: "Pizza Margherita" },
  "pizza-calabresa":   { bg: "#8B0000", fg: "#C8151B", label: "Pizza Calabresa" },
  "pizza-frango":      { bg: "#B8860B", fg: "#FFD700", label: "Pizza de Frango" },
  "pizza-portuguesa":  { bg: "#9B2335", fg: "#D4596A", label: "Pizza Portuguesa" },
  "pizza-queijos":     { bg: "#DAA520", fg: "#FFE066", label: "Pizza 4 Queijos" },
  "pizza-pepperoni":   { bg: "#A0200F", fg: "#D4451C", label: "Pizza Pepperoni" },
  "pizza-brocolis":    { bg: "#2D6A2D", fg: "#5EAD5E", label: "Pizza Brócolis" },
  "pizza-atum":        { bg: "#1B5E8A", fg: "#4A9ECC", label: "Pizza de Atum" },
  "pizza-veggie":      { bg: "#4A7C59", fg: "#7EBC8A", label: "Pizza Veggie" },
  "pizza-doce":        { bg: "#7B3F6E", fg: "#C47DB5", label: "Pizza Doce" },
  "combo-familia":     { bg: "#C8151B", fg: "#E85D60", label: "Combo Família" },
  "combo-casal":       { bg: "#E67E22", fg: "#F5A623", label: "Combo Casal" },
  "combo-esfihas":     { bg: "#8B4513", fg: "#CD853F", label: "Combo Esfihas" },
  "combo-doce":        { bg: "#7B3F6E", fg: "#C47DB5", label: "Combo Doce" },
  "bebida-refrigerante": { bg: "#C8151B", fg: "#E85D60", label: "Refrigerante" },
  "bebida-suco":       { bg: "#E67E22", fg: "#F5A623", label: "Suco" },
  "bebida-agua":       { bg: "#1B5E8A", fg: "#4A9ECC", label: "Água" },
  "bebida-cerveja":    { bg: "#5C4A00", fg: "#B8860B", label: "Cerveja" },
};
