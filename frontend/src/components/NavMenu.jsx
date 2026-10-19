import { useState } from 'react'
import SwatchLogo from './SwatchLogo'
import './css/NavMenu.css'

// Icons match the sidebar in the NTMS Dashboards ShopToday design
function Icon({children}) {
    return (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            {children}
        </svg>
    )
}

const MENU_ITEMS = [
    {
        label: 'Today',
        icon: <Icon><rect x="3" y="4" width="18" height="17" rx="2" /><path d="M3 9h18M8 2v4M16 2v4" /></Icon>,
    },
    {
        label: 'Appointments',
        icon: <Icon><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></Icon>,
    },
    {
        label: 'Clients',
        icon: <Icon><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 4-6 8-6s8 2 8 6" /></Icon>,
    },
    {
        label: 'Services & Skills',
        icon: <Icon><rect x="9" y="2" width="6" height="8" rx="1" /><path d="M6.5 10h11v9a3 3 0 0 1-3 3h-5a3 3 0 0 1-3-3z" /></Icon>,
    },
    {
        label: 'Commissions',
        icon: <Icon><path d="M4 20V10M10 20V4M16 20v-7M22 20H2" /></Icon>,
    },
    {
        label: 'Settings',
        icon: <Icon><circle cx="12" cy="12" r="3" /><path d="M19 12a7 7 0 0 0-.1-1.2l2-1.6-2-3.4-2.4 1a7 7 0 0 0-2-1.2L14 3h-4l-.5 2.6a7 7 0 0 0-2 1.2l-2.4-1-2 3.4 2 1.6a7 7 0 0 0 0 2.4l-2 1.6 2 3.4 2.4-1a7 7 0 0 0 2 1.2L10 21h4l.5-2.6a7 7 0 0 0 2-1.2l2.4 1 2-3.4-2-1.6c.1-.4.1-.8.1-1.2z" /></Icon>,
    },
]

//shops: [{shop_id, name}, ...], currShop: the open shop's id, onShopChange(shopId): called when another salon is picked
function NavMenu({onBack, shops = [], currShop, onShopChange}) {
    const [selected, setSelected] = useState('Today')

    return(
        <nav className="nav-menu" aria-label="Shop">
            <div className="nav-menu__logo">
                <SwatchLogo size={30} />
                <span>Color</span>
            </div>

            <label className="nav-menu__salon">
                <span className="nav-menu__salon-label">Salon</span>
                <select
                    className="nav-menu__salon-select"
                    value={currShop ?? ''}
                    onChange={(e) => onShopChange?.(e.target.value)}
                >
                    {shops.map((shop) => (
                        <option key={shop.shop_id} value={String(shop.shop_id)}>
                            {shop.name}
                        </option>
                    ))}
                </select>
                <svg className="nav-menu__salon-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M8 9l4-4 4 4M8 15l4 4 4-4" />
                </svg>
            </label>

            <ul className="nav-menu__list">
                {MENU_ITEMS.map((item) => (
                    <li key={item.label}>
                        <button
                            type="button"
                            className={`nav-menu__item ${selected === item.label ? 'nav-menu__item--selected' : ''}`}
                            aria-current={selected === item.label ? 'page' : undefined}
                            onClick={() => setSelected(item.label)}
                        >
                            {item.icon}
                            {item.label}
                        </button>
                    </li>
                ))}
            </ul>

            <button type="button" className="nav-menu__back" onClick={onBack}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M15 6l-6 6 6 6" />
                </svg>
                All salons
            </button>
        </nav>
    )
}

export default NavMenu;