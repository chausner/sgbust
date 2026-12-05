#pragma once

#include <span>

namespace sgbust
{
    class BitStreamReader
    {
        std::span<const unsigned char> data;
        size_t dataLengthInBits;
        size_t bitsDecoded;

    public:
        BitStreamReader(std::span<const unsigned char> data);

        unsigned int ReadBits(unsigned int numBits);

        size_t DataLengthInBits() const { return dataLengthInBits; }
        size_t BitsDecoded() const { return bitsDecoded; }
    };
}