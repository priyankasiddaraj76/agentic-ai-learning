
import { Dna, Activity } from "lucide-react";

function Header({ connectionStatus }) {

    const isConnected = connectionStatus === "connected";

    return (

        <header className="app-header">

            <div className="header-brand">

                <div className="brand-icon">
                    <Dna size={28} />
                </div>

                <div>
                    <h1>BioAgent</h1>
                    <p>Computational Biology AI Platform</p>
                </div>

            </div>

            <div className="connection-status">

                <span
                    className={`status-dot ${
                        isConnected ? "online" : "offline"
                    }`}
                />

                <Activity size={16} />

                <span>
                    {isConnected ? "API Connected" : "API Not Connected"}
                </span>

            </div>

        </header>
    );
}

export default Header;
