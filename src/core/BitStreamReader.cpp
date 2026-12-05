#include "core/BitStreamReader.h"

#include <cstring>
#include <stdexcept>

namespace sgbust
{
	BitStreamReader::BitStreamReader(std::span<const unsigned char> data) : data(data), bitsDecoded(0)
	{
		if (!data.empty())
		{
			unsigned char bitsInLastByte = data.back();
			if (bitsInLastByte == 0)
				dataLengthInBits = (data.size() - 1) * 8;
			else
				dataLengthInBits = (data.size() - 2) * 8 + bitsInLastByte;
		}
		else
		{
			dataLengthInBits = 0;
		}
	}

	unsigned int BitStreamReader::ReadBits(unsigned int numBits)
	{
		if (numBits > sizeof(unsigned int) * 8)
			throw std::invalid_argument("numBits out of range");
		if (bitsDecoded + numBits > dataLengthInBits)
			throw std::invalid_argument("numBits out of range");

		size_t readIndex = bitsDecoded / 8;

		unsigned int value;
		if (readIndex + sizeof(unsigned int) - 1 < data.size())
		{
			value = *reinterpret_cast<const unsigned int*>(&data[readIndex]);
		}
		else
		{
			value = 0;
			std::memcpy(&value, &data[readIndex], data.size() - readIndex);
		}

		value >>= bitsDecoded % 8;
		bitsDecoded += numBits;
		return value & ((1 << numBits) - 1);
	}
}