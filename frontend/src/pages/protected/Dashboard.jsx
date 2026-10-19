import React from 'react';
import { useNavigate, useParams } from 'react-router-dom'
import NavMenu from '../../components/NavMenu';
import './css/Dashboard.css'
import {useAuth} from '../../context/useAuth';
function Dashboard() {
    const navigate = useNavigate()
    //The shop id comes from the URL (/dashboard/:shopId), as a string
    const {shopId} = useParams()
    const {shopsOwned} = useAuth()

    function handleGoBack() {
        navigate(-1)
    }

    return(
        <div className="dashboard">
            <NavMenu onBack={handleGoBack} shops={shopsOwned} currShop={shopId} onShopChange={(shopId) => navigate(`/dashboard/${shopId}`)} />
            <div className="dashboard__content">

            </div>
        </div>
        
    )
}

export default Dashboard;
