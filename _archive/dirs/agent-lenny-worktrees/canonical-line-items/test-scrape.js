const axios = require('axios');

async function test() {
  try {
    const res = await axios.post('http://localhost:3001/api/scrape', {
      url: 'https://example.com'
    });
    console.log('Success:', res.data);
  } catch (err) {
    console.error('Error:', err.message);
    if (err.response) console.error(err.response.data);
  }
}

test();
