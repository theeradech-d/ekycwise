
import { EkycWiseClient } from '../src';
import path from 'path';

// Configuration
const API_URL = 'http://localhost:8000';
const API_KEY = 'user123'; // Default key from docker-compose.yml
const IMAGE_PATH = path.resolve(__dirname, '../../../test/test1.jpg');

// Initialize Client
const client = new EkycWiseClient({
    baseUrl: API_URL,
    apiKey: API_KEY
});

async function runTests() {
    console.log('Running SDK Tests...');
    console.log('Image Path:', IMAGE_PATH);
    console.log('API URL:', API_URL);

    try {
        console.log('\n--- 1. Testing Detect Glare ---');
        const glareRef = 'test-glare-' + Date.now();
        console.log(`Sending request with reference_id: ${glareRef}`);
        const glareResult = await client.detectGlare(IMAGE_PATH, glareRef);
        console.log('✅ Glare Detection Success!');
        console.log('Reference ID:', glareResult.reference_id);
        console.log('Glare Percentage:', glareResult.glare);
        console.log('Results:', JSON.stringify(glareResult.results, null, 2));

        console.log('\n--- 2. Testing Detect Segment ---');
        const segmentRef = 'test-segment-' + Date.now();
        console.log(`Sending request with reference_id: ${segmentRef}`);
        const segmentResult = await client.detectSegment(IMAGE_PATH, segmentRef);
        console.log('✅ Segment Detection Success!');
        console.log('Reference ID:', segmentResult.reference_id);
        console.log('Positive Zone:', segmentResult.positive_zone);
        console.log('Positive Box:', JSON.stringify(segmentResult.positive_box, null, 2));

    } catch (error: any) {
        console.error('\n❌ Test Failed:');
        if (error.response) {
            console.error('Status:', error.response.status);
            console.error('Data:', error.response.data);
        } else {
            console.error(error.message);
            console.error(error);
        }
        process.exit(1);
    }
}

runTests();
