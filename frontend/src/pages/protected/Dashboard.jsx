import React from 'react';
import { useNavigate, useParams } from 'react-router-dom'
import NavMenu from '../../components/NavMenu';
import './css/Dashboard.css'
import {useAuth} from '../../context/useAuth';
import {toLongDateString} from '../../utils/date';
function Dashboard() {
    const navigate = useNavigate()
    //The shop id comes from the URL (/dashboard/:shopId), as a string
    const {shopId} = useParams()
    const {shopsOwned} = useAuth()

    function handleGoBack() {
        navigate(-1)
    }

    function handleOnNewAppointment() {
        navigate(`/dashboard/${shopId}/new-appointment`)
    }
    return(
        <div className="dashboard">
            <NavMenu onBack={handleGoBack} shops={shopsOwned} currShop={shopId} onShopChange={(shopId) => navigate(`/dashboard/${shopId}`)} />
            <div className="dashboard__content">
                <div className="dashboard__header">
                    <div className="dashboard__title">
                        <p className="dashboard__date">{toLongDateString(new Date())}</p>
                        <h1>Today</h1>
                    </div>
                    <div className="dashboard__actions">
                        <button type="button" className="dashboard__button dashboard__button--secondary">
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                                strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                                <rect x="4" y="3" width="16" height="18" rx="2" />
                                <path d="M10 18h4" />
                            </svg>
                            Open for staff
                        </button>
                        <button type="button" className="dashboard__button dashboard__button--primary" onClick={handleOnNewAppointment}>
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                                strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                                <path d="M12 5v14M5 12h14" />
                            </svg>
                            New appointment
                        </button>
                    </div>
                </div>
            </div>
        </div>
        
    )
}

export default Dashboard;
