import { Header } from "@/components/layout/Header";
import { SearchBar } from "@/components/ui/SearchBar";

export default function HomePage() {
  return (
    <>
      <Header />
      <main className="page-main">
        <SearchBar />
      </main>
    </>
  );
}
