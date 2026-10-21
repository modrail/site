(function () {
    var links = Array.prototype.slice.call(document.querySelectorAll('.rail a'));
    var byId = {};
    links.forEach(function (link) {
        byId[link.getAttribute('href').slice(1)] = link;
    });

    // Anchors in document order. Tutorial anchors are divs nested inside a
    // tall parent section, so "first element intersecting a band" would pin
    // the marker to the parent for the whole track. Picking the last anchor
    // above a reading line handles nesting because order is preserved.
    var targets = links
        .map(function (link) { return document.getElementById(link.getAttribute('href').slice(1)); })
        .filter(Boolean);
    if (!targets.length) { return; }

    var rail = document.querySelector('.rail');
    var marker = document.createElement('span');
    marker.className = 'rail-marker';
    rail.appendChild(marker);
    rail.setAttribute('data-marker', 'on');

    var active = null;

    function setActive(link) {
        if (!link) { return; }
        if (link !== active) {
            links.forEach(function (other) { other.removeAttribute('aria-current'); });
            link.setAttribute('aria-current', 'true');
            active = link;
        }
        marker.style.height = link.offsetHeight + 'px';
        marker.style.transform = 'translateY(' + link.offsetTop + 'px)';
        marker.style.opacity = '1';

        // Keep the active entry visible when the rail itself scrolls.
        // Only the rail's own scrollTop moves, never the page.
        if (rail.scrollHeight > rail.clientHeight) {
            var top = link.offsetTop;
            var bottom = top + link.offsetHeight;
            if (top < rail.scrollTop) { rail.scrollTop = top - 8; }
            else if (bottom > rail.scrollTop + rail.clientHeight) {
                rail.scrollTop = bottom - rail.clientHeight + 8;
            }
        }
    }

    function currentLink() {
        var doc = document.documentElement;
        var atBottom = window.innerHeight + window.scrollY >= doc.scrollHeight - 2;
        if (atBottom) { return byId[targets[targets.length - 1].id]; }

        var line = window.innerHeight * 0.28;
        var found = targets[0];
        for (var i = 0; i < targets.length; i++) {
            if (targets[i].getBoundingClientRect().top - line <= 0) { found = targets[i]; }
            else { break; }
        }
        return byId[found.id];
    }

    // A click sets the marker immediately, then holds it while the smooth
    // scroll runs so intermediate positions cannot flicker it elsewhere.
    var lockedUntil = 0;
    links.forEach(function (link) {
        link.addEventListener('click', function () {
            lockedUntil = Date.now() + 700;
            setActive(link);
        });
    });

    var queued = false;
    function onScroll() {
        if (queued) { return; }
        queued = true;
        window.requestAnimationFrame(function () {
            queued = false;
            if (Date.now() < lockedUntil) { return; }
            setActive(currentLink());
        });
    }

    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', function () {
        lockedUntil = 0;
        setActive(currentLink());
    });

    setActive(currentLink());
})();
