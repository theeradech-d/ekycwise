
# eKYCWise Detection SDK (Node.js)

A TypeScript/Node.js SDK for the DocCrop Detection API.

## Installation

```bash
npm install @theeradech-d/ekycwise
# or
yarn add @theeradech-d/ekycwise
```

## Usage

```typescript
import { EkycWiseClient } from '@theeradech-d/ekycwise';
import fs from 'fs';

// Initialize Client
const client = new EkycWiseClient({
    baseUrl: 'http://localhost:8000',
    apiKey: 'user123'
});

async function main() {
    try {
        // 1. Detect Glare
        const glare = await client.detectGlare('./path/to/image.jpg', 'ref-001');
        console.log('Glare:', glare.glare, '%');
        console.log('Glare Boxes:', glare.results);

        // 2. Detect Segment
        const segment = await client.detectSegment('./path/to/image.jpg', 'ref-002');
        console.log('Positive Zone:', segment.positive_zone);
        console.log('Object Box:', segment.positive_box);
    } catch (error) {
        console.error('Error:', error);
    }
}

main();
```

## Building

```bash
npm run build
```

The output will be in the `dist/` directory.
