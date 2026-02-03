// Основной JavaScript файл

document.addEventListener('DOMContentLoaded', function() {
    // Инициализация при загрузке страницы
    console.log('Формирование команд');
    
    // Автофокус на поле поиска при нажатии Ctrl+F или Cmd+F
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
        document.addEventListener('keydown', function(e) {
            if ((e.ctrlKey || e.metaKey) && e.key === 'f') {
                e.preventDefault();
                searchInput.focus();
                searchInput.select();
            }
        });
    }
});
