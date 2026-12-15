(async function() {
  // Override confirm/alert to auto-accept
  const originalConfirm = window.confirm;
  const originalAlert = window.alert;

  window.confirm = function(message) {
    console.log('Confirm dialog auto-accepted:', message);
    return true;
  };

  window.alert = function(message) {
    console.log('Alert dialog auto-accepted:', message);
  };

  let processedCount = 0;

  try {
    console.log('🚀 Starting automation loop...');

    while (true) {
      // Step 1: Find the first results list row
      const firstRow = document.querySelector('tr.results-list-row');

      if (!firstRow) {
        console.log(`\n✅ All done! Processed ${processedCount} items.`);
        break;
      }

      processedCount++;
      console.log(`\n--- Processing item #${processedCount} ---`);

      // Step 2: Find and click the button in the row to open popup
      const button = firstRow.querySelector('button');

      if (!button) {
        console.error('❌ No button found in the row, skipping...');
        await new Promise(resolve => setTimeout(resolve, 1000));
        continue;
      }

      button.click();
      console.log('✓ Clicked button to open dropdown');

      // Step 3: Wait for popup to appear
      await new Promise(resolve => setTimeout(resolve, 500));

      // Step 4: Find the dropdown popup
      const dropdown = document.querySelector('ul.dropdown-button-actions');

      if (!dropdown) {
        console.error('❌ Dropdown popup not found, skipping...');
        await new Promise(resolve => setTimeout(resolve, 1000));
        continue;
      }
      console.log('✓ Found dropdown popup');

      // Step 5: Find and click the Remove button
      const removeButton = Array.from(dropdown.querySelectorAll('button'))
        .find(btn => btn.textContent.trim().toLowerCase().includes('remove'));

      if (!removeButton) {
        console.error('❌ Remove button not found, skipping...');
        await new Promise(resolve => setTimeout(resolve, 1000));
        continue;
      }

      removeButton.click();
      console.log('✓ Clicked Remove button');

      // Wait for removal to process
      await new Promise(resolve => setTimeout(resolve, 1500));
    }

  } catch (error) {
    console.error('❌ Error:', error);
    console.log(`Processed ${processedCount} items before error.`);
  } finally {
    // Restore original functions
    window.confirm = originalConfirm;
    window.alert = originalAlert;
    console.log('✓ Restored original alert/confirm functions');
  }
})();
