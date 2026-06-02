import { Outlet } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import Navbar from "../components/navbar";

const AdminLayout = () => {

  return (
    <div className="layout">

      <Sidebar />

      <div className="main">

        <Navbar />

        <Outlet />

      </div>

    </div>
  );
};

export default AdminLayout;