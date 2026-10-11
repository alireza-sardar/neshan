# Tahagasht hotel price cards

Scoped public DOM observed through the existing operator Chrome/CDP on 2026-10-11. Fixtures retain only the hotel price-card markup required for hotel/rate association; the enclosing heading is generic. Opaque gallery identifiers were removed. These are published advertised prices, not dated inventory quotes.

- `hotel-combinations.html`: first three cards from `https://www.tahagasht.com/tours/item/phuket-pattaya-mahan-7night`; repeated DUANGJITT is paired with two different Pattaya hotels.
- `hotel-three-city.html`: first card from `https://www.tahagasht.com/tours/item/phuket-pattaya-bangkok-mahan-9n`; Phuket, Pattaya, Bangkok in source card order.
- `hotel-single.html`: first card from `https://www.tahagasht.com/tours/item/kusadasi-iran-air-tour-6n`; MELIKE, three stars, BB, six nights.

Tests compare displayed price values, currencies, individual hotel facts and source card boundaries. Hidden sorting-price attributes must not replace rounded displayed prices. Live/source and saved-app verification is recorded in the OpenSpec hotel association change.

`hotel-fixed-single.html` and `hotel-fixed-package.html` retain the public package header, one traveler rate table and explicitly labelled fixed hotel section from Greece and round-China pages observed through operator CDP on 2026-10-11. Scripts, event handlers and unrelated page content are omitted. They demonstrate package-level rates outside individual price cards; hotel descriptions do not supply inferred cities, stars or meals.
