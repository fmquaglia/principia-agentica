// Focus the search input when the search toggle opens (desktop icon-only trigger).
// Material opens the search via the #__search checkbox; without this the focus
// stays on the label/body and the user has to click the input first.
document.addEventListener("change", function (event) {
  var target = event.target;
  if (target && target.id === "__search" && target.checked) {
    var input = document.querySelector(".md-search__input");
    if (input) {
      window.setTimeout(function () {
        input.focus();
        input.select();
      }, 0);
    }
  }
});
