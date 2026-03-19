export default function Footer({ isActive }) {
  return (
    <footer className={isActive ? "" : "hidden"}>
      <div>
        <h3>Research</h3>
        <a href="#">Research index</a>
        <a href="#">Research overview</a>
        <a href="#">Residency</a>
      </div>
      <div>
        <h3>Safety</h3>
        <a href="#">Safety approach</a>
        <a href="#">Security and privacy</a>
      </div>
      <div>
        <h3>Luciter</h3>
        <a href="#">Explore Luciter</a>
        <a href="#">Team</a>
        <a href="#">Enterprise</a>
        <a href="#">Download</a>
        <a href="#">Education</a>
      </div>
      <div>
        <h3>More</h3>
        <a href="#">News</a>
        <a href="#">Stories</a>
      </div>
    </footer>
  );
}
