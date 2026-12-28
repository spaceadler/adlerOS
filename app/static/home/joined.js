// The page's scripts come as one file (web/joined.py). One of them with a
// mistake stops them all, so this looks whether they ran to the end. If not,
// the page opens again with every file by itself: the rest works, and the
// console names the bad one.
"use strict";

{
  const here = new URL(location.href);
  if (here.searchParams.has("separate")) {
    // Only this once: a reload tries the joined ones again.
    here.searchParams.delete("separate");
    history.replaceState(null, "", here);
  } else if (document.querySelector('script[src^="/static/joined/"]') && document.documentElement.dataset.joined !== "all") {
    console.error("adlerOS: the joined scripts didn't run to the end, so they're loaded one by one");
    here.searchParams.set("separate", "1");
    location.replace(here);
  }
}
