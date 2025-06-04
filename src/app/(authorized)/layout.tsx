import Navbar from "@/components/navbar";
import Sidebar from "@/components/sidebar";

export default function Layout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <>
      <Sidebar />
      <div className="flex h-[calc(100vh-64px)] w-full flex-col bg-background px-5">
        <Navbar className="h-[64px]" />
        {children}
      </div>
    </>
  );
}
