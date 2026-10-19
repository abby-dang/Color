import React from 'react';
import { useNavigate } from 'react-router-dom'
import NavMenu from '../../components/NavMenu';
import './css/Dashboard.css'
function Dashboard({shopId}) {
    const navigate = useNavigate()

    function handleGoBack() {
        navigate(-1)
    }

    return(
        <div className="dashboard">
            <NavMenu onBack={handleGoBack}/>
            <div className="dashboard__content">

            </div>
        </div>
        
    )
}

export default Dashboard;
