// What the game has to say to the page it is in, and the motors of a controller: Unity's browser version does not know them, the browsers do.
mergeInto(LibraryManager.library, {
  PageReady: function () { if (window.hillsReady) window.hillsReady(); },
  PageTall: function () { return window.innerHeight | 0; },
  PadBuzz: function (low, high, ms) {
    var all = navigator.getGamepads ? navigator.getGamepads() : []; for (var i = 0; i < all.length; i++) {
      var m = all[i] && all[i].vibrationActuator; if (!m) continue; try { if (ms <= 0 && m.reset) m.reset(); else if (m.playEffect) m.playEffect('dual-rumble', { startDelay: 0, duration: ms, strongMagnitude: low, weakMagnitude: high }).catch(function () { }); } catch (e) { }
    }
  }
});
